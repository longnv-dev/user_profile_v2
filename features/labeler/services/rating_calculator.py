from math import pow
from features.labeler.domain.value_objects.rating_reason import RatingChangeReason
from features.labeler.domain.value_objects.rating_result import RatingResult


class RatingCalculator:
    """
    Domain Service: calculate new rating for labeler using Elo-based logic
    """

    MIN_RATING = 0
    MAX_RATING = 3000

    # thresholds (có thể đưa ra config sau)
    LOSS_THRESHOLD = 0.80
    DRAW_THRESHOLD = 0.90

    @staticmethod
    def calculate(
        *,
        current_rating: int,
        opponent_rating: int,
        quality_score: float,
    ) -> RatingResult:
        """
        Input:
            current_rating: rating hiện tại của labeler
            opponent_rating: benchmark / reviewer reference rating
            quality_score: chất lượng batch [0.0 – 1.0]

        Output:
            RatingResult(new_rating, delta, reason)
        """

        # ===== Guardrails =====
        if not (0.0 <= quality_score <= 1.0):
            raise ValueError("quality_score must be in [0.0, 1.0]")

        current_rating = RatingCalculator._clamp(
            current_rating,
            RatingCalculator.MIN_RATING,
            RatingCalculator.MAX_RATING,
        )

        # ===== Step 1: map quality → actual_score =====
        actual_score = RatingCalculator._map_quality_to_actual_score(
            quality_score
        )

        # ===== Step 2: expected score (Elo) =====
        expected_score = RatingCalculator._expected_score(
            current_rating=current_rating,
            opponent_rating=opponent_rating,
        )

        # ===== Step 3: K-factor =====
        k_factor = RatingCalculator._k_factor(current_rating)

        # ===== Step 4: Elo update =====
        raw_new_rating = current_rating + k_factor * (
            actual_score - expected_score
        )

        # ===== Step 5: clamp =====
        new_rating = int(
            RatingCalculator._clamp(
                round(raw_new_rating),
                RatingCalculator.MIN_RATING,
                RatingCalculator.MAX_RATING,
            )
        )

        delta = new_rating - current_rating

        reason = RatingCalculator._reason_from_actual_score(actual_score)

        return RatingResult(
            new_rating=new_rating,
            delta=delta,
            reason=reason,
        )

    # ========================
    # Internal helpers
    # ========================

    @staticmethod
    def _map_quality_to_actual_score(quality_score: float) -> float:
        if quality_score < RatingCalculator.LOSS_THRESHOLD:
            return 0.0
        if quality_score < RatingCalculator.DRAW_THRESHOLD:
            return 0.5
        return 1.0

    @staticmethod
    def _expected_score(
        *,
        current_rating: int,
        opponent_rating: int,
    ) -> float:
        return 1 / (
            1 + pow(10, (opponent_rating - current_rating) / 400)
        )

    @staticmethod
    def _k_factor(current_rating: int) -> int:
        if current_rating < 2000:
            return 32
        return 24

    @staticmethod
    def _clamp(value: float, min_value: int, max_value: int) -> float:
        return max(min_value, min(max_value, value))

    @staticmethod
    def _reason_from_actual_score(actual_score: float) -> str:
        if actual_score == 1.0:
            return RatingChangeReason.QUALITY_ACCEPTED
        if actual_score == 0.5:
            return RatingChangeReason.QUALITY_NEUTRAL
        return RatingChangeReason.QUALITY_PENALTY
