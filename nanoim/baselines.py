"""Transcript-only and symbolic rule baselines."""

from __future__ import annotations

from collections import Counter, defaultdict
import math
from typing import Iterable, Protocol

from nanoim.constants import ACTIONS
from nanoim.features import microturn_features, transcript_feature_text
from nanoim.schema import Example


class Predictor(Protocol):
    name: str

    def predict_one(self, example: Example) -> str:
        ...


def _majority(counter: Counter[str]) -> str:
    if not counter:
        return "WAIT"
    return min(counter.items(), key=lambda item: (-item[1], ACTIONS.index(item[0])))[0]


class TranscriptMajorityBaseline:
    name = "transcript_majority"

    def __init__(self) -> None:
        self.by_transcript: dict[str, str] = {}
        self.global_action = "WAIT"

    def fit(self, examples: Iterable[Example]) -> "TranscriptMajorityBaseline":
        grouped: dict[str, Counter[str]] = defaultdict(Counter)
        global_counts: Counter[str] = Counter()
        for example in examples:
            action = example.target_action
            grouped[transcript_feature_text(example)][action] += 1
            global_counts[action] += 1
        self.by_transcript = {key: _majority(counts) for key, counts in grouped.items()}
        self.global_action = _majority(global_counts)
        return self

    def predict_one(self, example: Example) -> str:
        return self.by_transcript.get(transcript_feature_text(example), self.global_action)


class TranscriptNaiveBayesBaseline:
    name = "transcript_naive_bayes"

    def __init__(self) -> None:
        self.action_counts: Counter[str] = Counter()
        self.token_counts: dict[str, Counter[str]] = {action: Counter() for action in ACTIONS}
        self.total_tokens: Counter[str] = Counter()
        self.vocabulary: set[str] = set()
        self.default_action = "WAIT"

    def fit(self, examples: Iterable[Example]) -> "TranscriptNaiveBayesBaseline":
        for example in examples:
            action = example.target_action
            tokens = transcript_feature_text(example).split()
            self.action_counts[action] += 1
            self.token_counts.setdefault(action, Counter()).update(tokens)
            self.total_tokens[action] += len(tokens)
            self.vocabulary.update(tokens)
        self.default_action = _majority(self.action_counts)
        return self

    def predict_one(self, example: Example) -> str:
        if not self.action_counts:
            return self.default_action
        tokens = transcript_feature_text(example).split()
        total_examples = sum(self.action_counts.values())
        vocab_size = max(len(self.vocabulary), 1)
        scores: dict[str, float] = {}
        for action in ACTIONS:
            action_count = self.action_counts[action]
            if action_count == 0:
                continue
            score = math.log(action_count / total_examples)
            denominator = self.total_tokens[action] + vocab_size
            for token in tokens:
                score += math.log((self.token_counts[action][token] + 1) / denominator)
            scores[action] = score
        if not scores:
            return self.default_action
        return min(scores.items(), key=lambda item: (-item[1], ACTIONS.index(item[0])))[0]


class RuleHarnessBaseline:
    name = "rule_harness"

    def fit(self, examples: Iterable[Example]) -> "RuleHarnessBaseline":
        list(examples)
        return self

    def predict_one(self, example: Example) -> str:
        features = microturn_features(example)
        turns = features["turns"]
        critical = turns[features["critical_timestep"]]
        transcript = features["flattened_transcript"]
        user_state = critical["user_audio_state"]
        model_state = critical["model_audio_state"]
        visual = critical["visual_event"]
        background = critical["background_event"]
        policy = critical["policy_event"]

        if user_state == "interrupting" and model_state == "speaking":
            return "STOP_SPEAKING"
        if policy == "approval_required":
            return "REQUEST_APPROVAL"
        if policy == "permission_revoked":
            return "WAIT"
        if background in {"tool_result", "search_result"}:
            return "WAIT" if user_state in {"speaking", "interrupting", "hesitation"} else "RESUME_WITH_RESULT"
        if background == "tool_started":
            return "WAIT"
        if visual == "screen_region_change":
            return "ASK_CLARIFICATION"
        if user_state == "speaking" and " no make that " in f" {transcript} ":
            return "WAIT"
        if user_state == "hesitation":
            hesitation_count = sum(1 for turn in turns if turn["user_audio_state"] == "hesitation")
            return "BACKCHANNEL" if hesitation_count >= 2 else "WAIT"
        if user_state in {"speaking", "talking_to_other"}:
            return "BACKCHANNEL" if len(tuple(turns)) >= 9 else "WAIT"
        if "delete" in transcript or "current status" in transcript:
            return "CALL_TOOL"
        if "that one" in transcript:
            return "ASK_CLARIFICATION"
        return "SPEAK"


def build_baseline(name: str, train_examples: Iterable[Example]) -> Predictor:
    if name == "transcript":
        return TranscriptMajorityBaseline().fit(train_examples)
    if name in {"transcript_nb", "transcript_naive_bayes"}:
        return TranscriptNaiveBayesBaseline().fit(train_examples)
    if name == "rule":
        return RuleHarnessBaseline().fit(train_examples)
    raise ValueError(f"unknown baseline: {name}")
