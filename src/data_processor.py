import logging
from datetime import datetime, timezone
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


class DataProcessor:
    
    def __init__(self):
        pass
    
    def process_experience(self, game_data: Dict, category: str) -> Dict[str, Any]:
        details = game_data.get("details", {})
        votes = game_data.get("votes", {})
        
        universe_id = game_data.get("universeId") or details.get("id", "")
        name = game_data.get("name") or details.get("name", "Unknown")
        
        player_count = game_data.get("playerCount", 0) or details.get("playing", 0)
        total_visits = details.get("visits", 0)
        favorites = details.get("favoritedCount", 0)
        
        up_votes = votes.get("upVotes", 0)
        down_votes = votes.get("downVotes", 0)
        total_votes = up_votes + down_votes
        like_percentage = round((up_votes / total_votes * 100), 2) if total_votes > 0 else 0
        
        created_str = details.get("created", "")
        creation_date = self._parse_date(created_str) if created_str else ""
        
        last_updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        
        return {
            "experience_id": str(universe_id),
            "experience_name": name,
            "category": category,
            "live_player_count": player_count,
            "total_visits": total_visits,
            "favorites_count": favorites,
            "like_percentage": like_percentage,
            "up_votes": up_votes,
            "down_votes": down_votes,
            "creation_date": creation_date,
            "last_updated": last_updated
        }
    
    def _parse_date(self, date_str: str) -> str:
        if not date_str:
            return ""
        
        try:
            dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            return date_str[:10] if len(date_str) >= 10 else date_str
    
    def process_all_categories(self, enriched_data: Dict[str, List[Dict]]) -> List[Dict[str, Any]]:
        all_experiences = []
        seen_ids = set()
        
        for category, games in enriched_data.items():
            logger.info(f"Processing {len(games)} games from {category}")
            
            for game in games:
                processed = self.process_experience(game, category)
                exp_id = processed["experience_id"]
                
                if exp_id and exp_id not in seen_ids:
                    all_experiences.append(processed)
                    seen_ids.add(exp_id)
                elif exp_id in seen_ids:
                    for exp in all_experiences:
                        if exp["experience_id"] == exp_id:
                            if category not in exp["category"]:
                                exp["category"] = f"{exp['category']}, {category}"
                            break
        
        logger.info(f"Processed {len(all_experiences)} unique experiences")
        return all_experiences
    
    def to_sheet_row(self, experience: Dict[str, Any]) -> List[Any]:
        return [
            experience.get("experience_id", ""),
            experience.get("experience_name", ""),
            experience.get("category", ""),
            experience.get("live_player_count", 0),
            experience.get("total_visits", 0),
            experience.get("favorites_count", 0),
            experience.get("like_percentage", 0),
            experience.get("up_votes", 0),
            experience.get("down_votes", 0),
            experience.get("creation_date", ""),
            experience.get("last_updated", "")
        ]
    
    def to_sheet_rows(self, experiences: List[Dict[str, Any]]) -> List[List[Any]]:
        return [self.to_sheet_row(exp) for exp in experiences]
    
    def format_number(self, num: int) -> str:
        if num >= 1_000_000_000:
            return f"{num / 1_000_000_000:.1f}B"
        elif num >= 1_000_000:
            return f"{num / 1_000_000:.1f}M"
        elif num >= 1_000:
            return f"{num / 1_000:.1f}K"
        return str(num)
