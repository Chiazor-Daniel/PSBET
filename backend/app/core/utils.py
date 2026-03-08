"""
Utility functions for data transformation
Handles MongoDB document to Pydantic model conversion
"""
from datetime import datetime
from typing import Any, Dict, List, Optional
from bson import ObjectId


def transform_id(doc: Dict[str, Any]) -> Dict[str, Any]:
    """
    Transform MongoDB _id to id field
    ONLY if id field doesn't already exist
    
    Args:
        doc: MongoDB document
        
    Returns:
        Transformed document with id field
    """
    if doc and "_id" in doc:
        # Only convert _id to id if id doesn't already exist
        if "id" not in doc:
            doc["id"] = str(doc["_id"])
        del doc["_id"]
    return doc


def serialize_datetime(obj: Any) -> Any:
    """
    Serialize datetime objects to ISO format strings
    
    Args:
        obj: Object that may contain datetime fields
        
    Returns:
        Object with datetime fields converted to strings
    """
    if isinstance(obj, datetime):
        return obj.isoformat()
    elif isinstance(obj, dict):
        return {k: serialize_datetime(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [serialize_datetime(item) for item in obj]
    return obj


def serialize_objectid(obj: Any) -> Any:
    """
    Serialize ObjectId to string
    
    Args:
        obj: Object that may contain ObjectId fields
        
    Returns:
        Object with ObjectId fields converted to strings
    """
    if isinstance(obj, ObjectId):
        return str(obj)
    elif isinstance(obj, dict):
        return {k: serialize_objectid(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [serialize_objectid(item) for item in obj]
    return obj


def transform_document(doc: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """
    Transform MongoDB document for Pydantic model compatibility
    - Converts _id to id
    - Serializes datetime objects to ISO strings
    - Serializes ObjectId to strings
    
    Args:
        doc: MongoDB document or None
        
    Returns:
        Transformed document or None
    """
    if not doc:
        return None
    
    # Transform _id to id
    doc = transform_id(doc)
    
    # Serialize datetime objects
    doc = serialize_datetime(doc)
    
    # Serialize ObjectId objects
    doc = serialize_objectid(doc)
    
    return doc


def transform_documents(docs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Transform a list of MongoDB documents
    
    Args:
        docs: List of MongoDB documents
        
    Returns:
        List of transformed documents
    """
    return [transform_document(doc) for doc in docs if doc]


def prepare_user_response(user: Dict[str, Any]) -> Dict[str, Any]:
    """
    Prepare user document for response
    Removes sensitive fields and transforms data
    
    Args:
        user: User document from MongoDB
        
    Returns:
        Transformed user document
    """
    user = transform_document(user)
    
    # Remove sensitive fields
    if user:
        user.pop("hashed_password", None)
        user.pop("reset_token", None)
        user.pop("reset_token_expires", None)
    
    return user


def prepare_match_response(match: Dict[str, Any]) -> Dict[str, Any]:
    """
    Prepare match document for response
    
    Args:
        match: Match document from MongoDB
        
    Returns:
        Transformed match document
    """
    match = transform_document(match)

    if match:
        # Get game name from game_id if not present
        if "game_name" not in match and "game_id" in match:
            game_names = {
                "fc25": "FC 25",
                "cod_mw3": "Call of Duty: MW3",
                "cod_warzone": "Call of Duty: Warzone",
                "nba2k24": "NBA 2K24"
            }
            match["game_name"] = game_names.get(match["game_id"], match["game_id"])

        # Ensure all required fields exist with defaults
        match.setdefault("game_name", "Unknown")
        match.setdefault("match_type", "1v1")  # Default match type
        match.setdefault("creator_username", "Unknown")
        match.setdefault("opponent_username", None)
        match.setdefault("winner_username", None)
        match.setdefault("creator_submitted", False)
        match.setdefault("opponent_submitted", False)
        match.setdefault("creator_result", None)
        match.setdefault("opponent_result", None)
        match.setdefault("result_submitted_at", None)
        match.setdefault("completed_at", None)

    return match


def prepare_tournament_response(tournament: Dict[str, Any]) -> Dict[str, Any]:
    """
    Prepare tournament document for response
    
    Args:
        tournament: Tournament document from MongoDB
        
    Returns:
        Transformed tournament document
    """
    tournament = transform_document(tournament)

    if tournament:
        # Transform participants from list of IDs to list of dicts
        participants = tournament.get("participants", [])
        if participants and isinstance(participants[0], str):
            # Convert string IDs to dict objects
            tournament["participants"] = [{"user_id": str(p)} for p in participants]

        # Add computed fields
        tournament["current_participants"] = len(tournament.get("participants", []))

        # Get game name from game_id
        game_names = {
            "fc25": "FC 25",
            "cod_mw3": "Call of Duty: MW3",
            "cod_warzone": "Call of Duty: Warzone",
            "nba2k24": "NBA 2K24"
        }
        tournament["game_name"] = game_names.get(tournament.get("game_id", ""), tournament.get("game_id", "Unknown"))

        # Ensure bracket exists
        tournament.setdefault("bracket", None)
        tournament.setdefault("started_at", None)
        tournament.setdefault("completed_at", None)
        tournament.setdefault("winner_id", None)
        tournament.setdefault("bracket_matches", [])

    return tournament

