import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import accuracy_score, classification_report, precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from torch.utils.data import DataLoader, RandomSampler, TensorDataset
from transformers import DistilBertModel, DistilBertTokenizer

AI_DIR = Path(__file__).resolve().parent
DATASET_PATH = AI_DIR / "negotiation_intents_dataset.json"
ARTIFACTS_DIR = AI_DIR / "artifacts"
MODEL_WEIGHTS_PATH = ARTIFACTS_DIR / "yujit_distilbert.pt"
LABELS_PATH = ARTIFACTS_DIR / "label_classes.json"
EVAL_REPORT_PATH = ARTIFACTS_DIR / "eval_report.json"

MAX_SEQ_LEN = 64
NUM_CLASSES = 7


class BERT_Arch(nn.Module):
    """Upgraded from legacy model_bert.py: DistilBERT encoder + 3-layer MLP head."""

    def __init__(self, bert: DistilBertModel, num_classes: int = NUM_CLASSES):
        super().__init__()
        self.bert = bert
        self.dropout = nn.Dropout(0.2)
        self.relu = nn.ReLU()
        self.fc1 = nn.Linear(768, 512)
        self.fc2 = nn.Linear(512, 256)
        self.fc3 = nn.Linear(256, num_classes)
        self.softmax = nn.LogSoftmax(dim=1)

    def forward(self, sent_id: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
        cls_hs = self.bert(sent_id, attention_mask=mask)[0][:, 0]
        x = self.dropout(self.relu(self.fc1(cls_hs)))
        x = self.dropout(self.relu(self.fc2(x)))
        x = self.softmax(self.fc3(x))
        return x


def _load_dataset() -> Tuple[List[str], List[str]]:
    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    texts, labels = [], []
    for intent in data["intents"]:
        tag = intent["tag"]
        for pattern in intent["patterns"]:
            texts.append(pattern)
            labels.append(tag)
    return texts, labels


def _clean_text(text: str) -> str:
    # Keep numbers and currency normalized so BERT sees meaningful structure
    text = text.strip()
    text = re.sub(r"\s+", " ", text)
    return text


def train_and_evaluate(epochs: int = 35, batch_size: int = 16, lr: float = 1e-3, seed: int = 42) -> Dict:
    """Train the upgraded BERT_Arch on stratified train split and evaluate on held-out test split."""
    torch.manual_seed(seed)
    np.random.seed(seed)
    device = torch.device("cpu")

    texts, labels = _load_dataset()
    le = LabelEncoder()
    encoded_labels = le.fit_transform(labels)

    X_train, X_test, y_train, y_test = train_test_split(
        texts, encoded_labels, test_size=0.25, random_state=seed, stratify=encoded_labels
    )

    tokenizer = DistilBertTokenizer.from_pretrained("distilbert-base-uncased")
    bert = DistilBertModel.from_pretrained("distilbert-base-uncased")
    for param in bert.parameters():
        param.requires_grad = False

    def encode_texts(text_list: List[str]):
        tokens = tokenizer(
            [_clean_text(t) for t in text_list],
            max_length=MAX_SEQ_LEN,
            padding="max_length",
            truncation=True,
            return_token_type_ids=False,
        )
        return torch.tensor(tokens["input_ids"]), torch.tensor(tokens["attention_mask"])

    train_seq, train_mask = encode_texts(X_train)
    train_y = torch.tensor(y_train, dtype=torch.long)
    train_loader = DataLoader(
        TensorDataset(train_seq, train_mask, train_y),
        sampler=RandomSampler(TensorDataset(train_seq, train_mask, train_y)),
        batch_size=batch_size,
    )

    model = BERT_Arch(bert, num_classes=len(le.classes_)).to(device)
    optimizer = torch.optim.AdamW(
        [p for p in model.parameters() if p.requires_grad], lr=lr
    )
    criterion = nn.NLLLoss()

    # Proper epoch loop (fixes legacy bug where return was inside the batch loop)
    for _ in range(epochs):
        model.train()
        for sent_id, mask, batch_y in train_loader:
            optimizer.zero_grad()
            preds = model(sent_id.to(device), mask.to(device))
            loss = criterion(preds, batch_y.to(device))
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()

    # Held-out evaluation
    model.eval()
    test_seq, test_mask = encode_texts(X_test)
    with torch.no_grad():
        logits = model(test_seq.to(device), test_mask.to(device))
        y_pred = torch.argmax(logits, dim=1).cpu().numpy()

    acc = float(accuracy_score(y_test, y_pred))
    precision, recall, macro_f1, _ = precision_recall_fscore_support(
        y_test, y_pred, average="macro", zero_division=0
    )
    per_class = classification_report(
        y_test, y_pred, target_names=le.classes_.tolist(), output_dict=True, zero_division=0
    )

    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    # Save only trainable head weights + metadata for fast loading
    head_state = {
        k: v for k, v in model.state_dict().items() if not k.startswith("bert.")
    }
    torch.save(head_state, MODEL_WEIGHTS_PATH)
    with open(LABELS_PATH, "w", encoding="utf-8") as f:
        json.dump(le.classes_.tolist(), f, indent=2)

    report = {
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "accuracy": round(acc, 4),
        "precision_macro": round(float(precision), 4),
        "recall_macro": round(float(recall), 4),
        "macro_f1": round(float(macro_f1), 4),
        "classes": le.classes_.tolist(),
        "per_class": per_class,
    }
    with open(EVAL_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report


class IntentClassifier:
    """Singleton-friendly DistilBERT intent classifier with deterministic keyword fallback."""

    _instance: Optional["IntentClassifier"] = None

    def __init__(self, load_bert: bool = True):
        self.device = torch.device("cpu")
        self.model: Optional[BERT_Arch] = None
        self.tokenizer: Optional[DistilBertTokenizer] = None
        self.classes: List[str] = []
        self.bert_ready = False

        if load_bert:
            self._try_load_bert()

    @classmethod
    def get_instance(cls) -> "IntentClassifier":
        if cls._instance is None:
            cls._instance = cls(load_bert=True)
        return cls._instance

    def _try_load_bert(self):
        try:
            if not MODEL_WEIGHTS_PATH.exists() or not LABELS_PATH.exists():
                return
            with open(LABELS_PATH, "r", encoding="utf-8") as f:
                self.classes = json.load(f)
            self.tokenizer = DistilBertTokenizer.from_pretrained("distilbert-base-uncased")
            bert = DistilBertModel.from_pretrained("distilbert-base-uncased")
            for p in bert.parameters():
                p.requires_grad = False
            model = BERT_Arch(bert, num_classes=len(self.classes))
            head_state = torch.load(MODEL_WEIGHTS_PATH, map_location=self.device, weights_only=True)
            model.load_state_dict(head_state, strict=False)
            model.eval()
            self.model = model.to(self.device)
            self.bert_ready = True
        except Exception:
            self.bert_ready = False

    def predict(self, text: str) -> Dict[str, object]:
        cleaned = _clean_text(text)
        if not cleaned:
            return {"intent": "product_inquiry", "confidence": 0.0, "engine": "fallback"}

        if self.bert_ready and self.model is not None and self.tokenizer is not None:
            tokens = self.tokenizer(
                [cleaned],
                max_length=MAX_SEQ_LEN,
                padding="max_length",
                truncation=True,
                return_token_type_ids=False,
            )
            seq = torch.tensor(tokens["input_ids"]).to(self.device)
            mask = torch.tensor(tokens["attention_mask"]).to(self.device)
            with torch.no_grad():
                log_probs = self.model(seq, mask)
                probs = torch.exp(log_probs)[0].cpu().numpy()
            idx = int(np.argmax(probs))
            return {
                "intent": self.classes[idx],
                "confidence": round(float(probs[idx]), 4),
                "engine": "distilbert",
            }

        return self._rule_fallback(cleaned)

    @staticmethod
    def _rule_fallback(text: str) -> Dict[str, object]:
        lower = text.lower()
        if any(k in lower for k in ["walk away", "walking away", "exit", "quit", "bye", "goodbye", "cancel negotiation", "not buying", "backing out"]):
            return {"intent": "negotiation_exit", "confidence": 0.78, "engine": "rule_fallback"}
        if any(k in lower for k in ["accept", "deal", "i'll take it", "agreed", "close it", "buy it", "sounds fair"]):
            return {"intent": "acceptance", "confidence": 0.80, "engine": "rule_fallback"}
        if any(k in lower for k in ["reject", "decline", "no deal", "cannot accept", "can't do that", "too steep", "refuse"]):
            return {"intent": "rejection", "confidence": 0.78, "engine": "rule_fallback"}
        if "budget" in lower or "afford" in lower or "spending limit" in lower or "at most" in lower:
            return {"intent": "budget_disclosure", "confidence": 0.80, "engine": "rule_fallback"}
        if re.search(r"(?:₹|rs\.?|inr|\$)?\s*\d[\d,]*(?:\.\d+)?k?", lower) and any(
            w in lower for w in ["pay", "offer", "take", "how about", "propose", "close at", "make it", "meet at", "counter"]
        ):
            return {"intent": "counter_offer", "confidence": 0.82, "engine": "rule_fallback"}
        if any(k in lower for k in ["discount", "lower", "reduce", "better price", "too high", "expensive", "negotiate", "cheaper"]):
            return {"intent": "discount_request", "confidence": 0.76, "engine": "rule_fallback"}
        return {"intent": "product_inquiry", "confidence": 0.65, "engine": "rule_fallback"}
