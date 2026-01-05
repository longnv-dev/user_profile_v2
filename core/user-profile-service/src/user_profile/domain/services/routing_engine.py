"""Routing Engine Domain Service.

Matches batches to eligible labelers based on skills, rating, and capacity.
Implements pre-routing strategy per ADR-002.
"""

from uuid import UUID

from assignment.domain.entities.labeler_profile import LabelerProfile
from assignment.domain.value_objects.quality_tier import QualityTier
from assignment.domain.value_objects.skills import Skills


class RoutingEngine:
    """Domain service for batch-labeler matching.

    Filters and ranks labelers based on:
    1. Skill match (required skills)
    2. Rating threshold (tier-based minimum)
    3. Capacity (max concurrent batches)
    4. Timezone overlap (optional, for real-time work)

    Algorithm: Weighted scoring
    - Skill match: 40%
    - Rating: 30%
    - Availability: 20%
    - Timezone: 10%
    """

    # Weights for scoring
    SKILL_WEIGHT = 0.40
    RATING_WEIGHT = 0.30
    AVAILABILITY_WEIGHT = 0.20
    TIMEZONE_WEIGHT = 0.10

    # Max rating for normalization
    MAX_RATING = 3000

    def find_eligible_labelers(
        self,
        profiles: list[LabelerProfile],
        required_skills: Skills,
        quality_tier: QualityTier,
        preferred_timezone: int | None = None,
    ) -> list[UUID]:
        """Find labelers eligible for a batch.

        Args:
            profiles: Available labeler profiles.
            required_skills: Skills required for the batch.
            quality_tier: Quality tier (determines min rating).
            preferred_timezone: Optional UTC offset for timezone matching.

        Returns:
            List of eligible labeler IDs, sorted by match score (best first).
        """
        min_rating = quality_tier.min_rating_required

        eligible: list[tuple[float, UUID]] = []

        for profile in profiles:
            # Filter: Must have required skills
            if not profile.verified_skills.matches(required_skills):
                continue

            # Filter: Must meet minimum rating
            if profile.rating < min_rating:
                continue

            # Filter: Must have capacity
            if not profile.has_capacity:
                continue

            # Calculate match score
            score = self._calculate_match_score(
                profile=profile,
                required_skills=required_skills,
                preferred_timezone=preferred_timezone,
            )

            eligible.append((score, profile.labeler_id))

        # Sort by score descending (best matches first)
        eligible.sort(key=lambda x: x[0], reverse=True)

        return [labeler_id for _, labeler_id in eligible]

    def _calculate_match_score(
        self,
        profile: LabelerProfile,
        required_skills: Skills,
        preferred_timezone: int | None,
    ) -> float:
        """Calculate match score for a labeler-batch pair.

        Args:
            profile: Labeler profile.
            required_skills: Required skills for batch.
            preferred_timezone: Preferred timezone offset.

        Returns:
            Match score (0.0 to 1.0).
        """
        # Skill score: percentage of matched skills (already filtered, so 100%)
        # But we can give bonus for extra relevant skills
        skill_score = 1.0

        # Rating score: normalized rating (0-3000 -> 0-1)
        rating_score = profile.rating / self.MAX_RATING

        # Availability score: based on available slots
        # More slots = higher score
        available_slots = profile.available_slots
        max_slots = profile.max_concurrent_batches
        availability_score = available_slots / max_slots if max_slots > 0 else 0

        # Timezone score: based on overlap
        if preferred_timezone is not None:
            tz_diff = abs(profile.timezone_offset - preferred_timezone)
            # Full score if within 3 hours, decreasing after
            timezone_score = max(0, 1 - (tz_diff / 12))
        else:
            timezone_score = 0.5  # Neutral if no preference

        # Weighted sum
        total_score = (
            skill_score * self.SKILL_WEIGHT
            + rating_score * self.RATING_WEIGHT
            + availability_score * self.AVAILABILITY_WEIGHT
            + timezone_score * self.TIMEZONE_WEIGHT
        )

        return total_score

    def filter_for_pool_query(
        self,
        profile: LabelerProfile,
        batch_required_skills: Skills,
        batch_quality_tier: QualityTier,
    ) -> bool:
        """Check if labeler should see a batch in their pool.

        Used for real-time pool filtering (backup to pre-routing).

        Args:
            profile: Labeler's profile.
            batch_required_skills: Skills required for the batch.
            batch_quality_tier: Quality tier of the batch.

        Returns:
            True if batch should be visible to labeler.
        """
        return profile.can_work_on(
            required_skills=batch_required_skills,
            min_rating=batch_quality_tier.min_rating_required,
        ) and profile.has_capacity
