"""Tool: search the menu with the TF-IDF vector store."""

from strands import tool

from agent import rag


@tool
def search_menu(query: str) -> dict:
    """Find dishes that match a description, craving or ingredient.

    Takes one input, `query`: the user's words about what they feel like
    eating, for example "something spicy" or "fried chicken". Returns the top
    3 matches with name, category, price, description and score. If there
    are no matches, say the menu has nothing matching and offer list_food.
    """
    matches = rag.search(rag.ensure_index(), query, top_k=3)
    return {"query": query, "matches": matches}
