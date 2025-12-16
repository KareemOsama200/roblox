import requests
import logging
import os
import json
from typing import Dict, List, Optional, Any, Tuple
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from src.config import (
    ROBLOX_GAMES_API,
    REQUEST_TIMEOUT,
    MAX_RETRIES,
    MAX_EXPERIENCES_PER_CATEGORY
)

logger = logging.getLogger(__name__)

EXPLORE_API_BASE = "https://apis.roblox.com/explore-api/v1"
FALLBACK_PLACE_IDS = [
    2753915549,   # Blox Fruits
    2474168535,   # Adopt Me!
    920587237,    # Tower of Hell  
    1537690962,   # Brookhaven RP
    4976884505,   # BedWars
    6284583030,   # DOORS
    5774721036,   # Blade Ball
    5839456556,   # Slap Battles
    185655149,    # Welcome to Bloxburg
    6399694929,   # Pet Simulator 99
    3956818381,   # King Legacy
    4558804255,   # Shindo Life
    8304191830,   # Anime Defenders
    2788229376,   # Arsenal
    4922632661,   # Piggy
    6516141723,   # Da Hood
    4652873167,   # Anime Fighters Simulator
    2592428848,   # Pet Simulator X
    1224212277,   # Build A Boat For Treasure
    7449448337,   # Toilet Tower Defense
    1962086868,   # Tower Defense Simulator
    5060882268,   # Demonfall
    4872321990,   # Greenville
    6207059392,   # Evade
    4442272183,   # The Mimic
    5853107391,   # Military Tycoon
    3759218498,   # Grand Piece Online
    4116776620,   # Driving Empire
    4754324399,   # A One Piece Game
    4890641797,   # Anime Adventures
    15532962292,  # Rivals
    10275826693,  # Break In 2
    17550868752,  # Dress to Impress
    16033173781,  # Fisch
    16732694052,  # Jujutsu Infinite
]

CATEGORY_SORTS = {
    "Top Playing Now": "top-playing-now",
    "Top Trending": "top-trending",
    "Up-and-Coming": "up-and-coming",
}


def load_fallback_games() -> List[int]:
    custom_file = os.getenv("CUSTOM_GAMES_FILE", "games_list.json")
    if os.path.exists(custom_file):
        try:
            with open(custom_file, 'r') as f:
                data = json.load(f)
                if isinstance(data, list):
                    logger.info(f"Loaded {len(data)} fallback games from {custom_file}")
                    return data
                elif isinstance(data, dict) and "place_ids" in data:
                    logger.info(f"Loaded {len(data['place_ids'])} fallback games from {custom_file}")
                    return data["place_ids"]
        except Exception as e:
            logger.warning(f"Failed to load custom games list: {e}")
    return FALLBACK_PLACE_IDS


class RobloxFetcher:
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/json",
            "Accept-Language": "en-US,en;q=0.5",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        self._universe_id_cache: Dict[int, int] = {}
        self._fallback_place_ids = load_fallback_games()
        self._using_fallback = False
    
    @retry(
        stop=stop_after_attempt(MAX_RETRIES),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.RequestException, requests.Timeout))
    )
    def _make_request(self, url: str, params: Optional[Dict] = None) -> Any:
        try:
            response = self.session.get(url, params=params, timeout=REQUEST_TIMEOUT)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed for {url}: {e}")
            raise
    
    def _fetch_live_category(self, sort_id: str, count: int = 50) -> List[Dict]:
        url = f"{EXPLORE_API_BASE}/get-sort-content"
        params = {
            "sessionId": "analytics-session",
            "sortId": sort_id,
            "countPerSort": min(count, 100)
        }
        
        try:
            data = self._make_request(url, params)
            games = data.get("games", [])
            logger.info(f"Fetched {len(games)} games from live API for '{sort_id}'")
            return games
        except Exception as e:
            logger.warning(f"Failed to fetch live category '{sort_id}': {e}")
            return []
    
    def fetch_live_categories(self) -> Dict[str, List[Dict]]:
        results = {}
        any_success = False
        
        for category_name, sort_id in CATEGORY_SORTS.items():
            games = self._fetch_live_category(sort_id, MAX_EXPERIENCES_PER_CATEGORY)
            if games:
                any_success = True
                results[category_name] = games
                logger.info(f"Category '{category_name}': {len(games)} live games")
            else:
                results[category_name] = []
        
        return results if any_success else {}
    
    def place_id_to_universe_id(self, place_id: int) -> Optional[int]:
        if place_id in self._universe_id_cache:
            return self._universe_id_cache[place_id]
        
        url = f"https://apis.roblox.com/universes/v1/places/{place_id}/universe"
        try:
            data = self._make_request(url)
            universe_id = data.get("universeId")
            if universe_id:
                self._universe_id_cache[place_id] = universe_id
            return universe_id
        except Exception as e:
            logger.warning(f"Failed to get universe ID for place {place_id}: {e}")
            return None
    
    def _get_fallback_games(self) -> List[Dict]:
        if hasattr(self, '_cached_fallback_games') and self._cached_fallback_games:
            return self._cached_fallback_games
        
        place_ids = self._fallback_place_ids[:MAX_EXPERIENCES_PER_CATEGORY * 3]
        universe_ids = []
        
        for place_id in place_ids:
            uid = self.place_id_to_universe_id(place_id)
            if uid:
                universe_ids.append(uid)
        
        logger.info(f"Converted {len(universe_ids)} fallback place IDs to universe IDs")
        
        details = self.fetch_game_details(universe_ids)
        
        valid_games = []
        for uid in universe_ids:
            if uid in details:
                game = details[uid]
                valid_games.append({
                    "universeId": uid,
                    "playing": game.get("playing", 0),
                    "name": game.get("name", "Unknown"),
                    "playerCount": game.get("playing", 0),
                    "totalUpVotes": 0,
                    "totalDownVotes": 0
                })
        
        valid_games.sort(key=lambda x: x["playing"], reverse=True)
        self._cached_fallback_games = valid_games
        return valid_games
    
    def _fetch_fallback_categories(self) -> Dict[str, List[Dict]]:
        logger.warning("Using fallback game list (live API unavailable)")
        self._using_fallback = True
        
        valid_games = self._get_fallback_games()
        chunk_size = max(1, len(valid_games) // 3)
        
        return {
            "Top Playing Now": valid_games[:chunk_size],
            "Top Trending": valid_games[chunk_size:chunk_size*2],
            "Up-and-Coming": valid_games[chunk_size*2:]
        }
    
    def _get_fallback_for_category(self, category_name: str) -> List[Dict]:
        valid_games = self._get_fallback_games()
        chunk_size = max(1, len(valid_games) // 3)
        
        category_map = {
            "Top Playing Now": valid_games[:chunk_size],
            "Top Trending": valid_games[chunk_size:chunk_size*2],
            "Up-and-Coming": valid_games[chunk_size*2:]
        }
        
        return category_map.get(category_name, valid_games[:chunk_size])
    
    def fetch_game_details(self, universe_ids: List[int]) -> Dict[int, Dict]:
        if not universe_ids:
            return {}
        
        batch_size = 50
        all_details = {}
        
        for i in range(0, len(universe_ids), batch_size):
            batch = universe_ids[i:i + batch_size]
            url = ROBLOX_GAMES_API
            params = {"universeIds": ",".join(map(str, batch))}
            
            try:
                data = self._make_request(url, params)
                for game in data.get("data", []):
                    all_details[game["id"]] = game
            except Exception as e:
                logger.error(f"Failed to fetch game details for batch: {e}")
        
        return all_details
    
    def fetch_game_votes(self, universe_ids: List[int]) -> Dict[int, Dict]:
        if not universe_ids:
            return {}
        
        batch_size = 50
        all_votes = {}
        
        for i in range(0, len(universe_ids), batch_size):
            batch = universe_ids[i:i + batch_size]
            url = f"{ROBLOX_GAMES_API}/votes"
            params = {"universeIds": ",".join(map(str, batch))}
            
            try:
                data = self._make_request(url, params)
                for vote in data.get("data", []):
                    all_votes[vote["id"]] = vote
            except Exception as e:
                logger.error(f"Failed to fetch game votes for batch: {e}")
        
        return all_votes
    
    def fetch_all_categories(self) -> Dict[str, List[Dict]]:
        logger.info("Attempting to fetch live front-page categories from Roblox API...")
        
        live_data = self.fetch_live_categories()
        results = {}
        fallback_categories = []
        
        for category_name in CATEGORY_SORTS.keys():
            games = live_data.get(category_name, [])
            
            if games:
                formatted_games = []
                for game in games:
                    formatted_games.append({
                        "universeId": game.get("universeId"),
                        "name": game.get("name", "Unknown"),
                        "playerCount": game.get("playerCount", 0),
                        "totalUpVotes": game.get("totalUpVotes", 0),
                        "totalDownVotes": game.get("totalDownVotes", 0)
                    })
                results[category_name] = formatted_games
                logger.info(f"Category '{category_name}': {len(formatted_games)} live games")
            else:
                fallback_games = self._get_fallback_for_category(category_name)
                results[category_name] = fallback_games
                fallback_categories.append(category_name)
                logger.warning(f"Category '{category_name}': Using {len(fallback_games)} fallback games (live API failed)")
        
        if fallback_categories:
            self._using_fallback = True
            self._fallback_categories = fallback_categories
            logger.warning(f"Partial fallback used for categories: {', '.join(fallback_categories)}")
        else:
            self._using_fallback = False
            self._fallback_categories = []
            logger.info("Successfully fetched all categories from live API")
        
        return results
    
    def enrich_game_data(self, games_by_category: Dict[str, List[Dict]]) -> Dict[str, List[Dict]]:
        all_universe_ids = set()
        for games in games_by_category.values():
            for game in games:
                if "universeId" in game and game["universeId"]:
                    all_universe_ids.add(game["universeId"])
        
        universe_ids_list = list(all_universe_ids)
        
        logger.info(f"Fetching full details for {len(universe_ids_list)} unique games...")
        details = self.fetch_game_details(universe_ids_list)
        logger.info(f"Got details for {len(details)} games")
        
        logger.info("Fetching vote data...")
        votes = self.fetch_game_votes(universe_ids_list)
        logger.info(f"Got votes for {len(votes)} games")
        
        enriched = {}
        for category, games in games_by_category.items():
            enriched_games = []
            for game in games:
                universe_id = game.get("universeId")
                if not universe_id:
                    continue
                
                enriched_game = {**game}
                
                if universe_id in details:
                    enriched_game["details"] = details[universe_id]
                    enriched_game["name"] = details[universe_id].get("name", game.get("name", "Unknown"))
                    enriched_game["playerCount"] = details[universe_id].get("playing", game.get("playerCount", 0))
                
                if universe_id in votes:
                    enriched_game["votes"] = votes[universe_id]
                elif game.get("totalUpVotes", 0) > 0:
                    enriched_game["votes"] = {
                        "upVotes": game.get("totalUpVotes", 0),
                        "downVotes": game.get("totalDownVotes", 0)
                    }
                
                enriched_games.append(enriched_game)
            
            enriched[category] = enriched_games
        
        return enriched
    
    def is_using_fallback(self) -> bool:
        return self._using_fallback
    
    def get_fallback_categories(self) -> List[str]:
        return getattr(self, '_fallback_categories', [])
