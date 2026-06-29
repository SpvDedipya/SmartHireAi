"""
app/services/ranker.py – Candidate Ranker logic.
"""

from typing import List, Dict, Any
from app.schemas.match import CandidateRankEntry, ScoreBreakdown

class CandidateRanker:
    """
    Ranks scored candidates by total_score in descending order
    and assigns ordinal rank values.
    """
    def rank(self, scored_candidates: List[Dict[str, Any]]) -> List[CandidateRankEntry]:
        # Sort candidates descending by total_score
        sorted_candidates = sorted(
            scored_candidates,
            key=lambda x: x.get("total_score", 0.0),
            reverse=True
        )
        
        rankings = []
        for idx, item in enumerate(sorted_candidates, start=1):
            breakdown_dict = item.get("breakdown", {})
            if isinstance(breakdown_dict, ScoreBreakdown):
                breakdown = breakdown_dict
            else:
                breakdown = ScoreBreakdown(
                    semantic_similarity=breakdown_dict.get("semantic_similarity", 0.0),
                    ontology_skills=breakdown_dict.get("ontology_skills", 0.0),
                    experience_depth=breakdown_dict.get("experience_depth", 0.0),
                    domain_experience=breakdown_dict.get("domain_experience", 0.0),
                )
            
            rankings.append(
                CandidateRankEntry(
                    rank=idx,
                    candidate_id=item.get("candidate_id", ""),
                    name=item.get("name", ""),
                    total_score=round(item.get("total_score", 0.0), 1),
                    breakdown=breakdown,
                    confidence_score=round(item.get("confidence_score", 0.0), 2),
                    explanations=item.get("explanations", []),
                    missing_critical_skills=item.get("missing_critical_skills", []),
                )
            )
        return rankings
