from __future__ import annotations

from typing import Any, Dict, List, Optional

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_groq import ChatGroq
from langchain.pydantic_v1 import BaseModel, Field
from langchain.schema import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain.tools import StructuredTool
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

from .menu_service import MenuService


class MenuLookupInput(BaseModel):
    query: Optional[str] = Field(None, description="A short natural-language description of what the guest wants.")
    dietary_preferences: List[str] = Field(
        default_factory=list,
        description="Dietary preferences or constraints to apply (vegan, gluten-free, nut-free, etc.).",
    )
    meal_period: Optional[str] = Field(
        None,
        description="Meal period such as breakfast, lunch, dinner, or late-night if the guest specifies timing.",
    )


class OrderItemInput(BaseModel):
    name: str = Field(..., description="Exact menu item name.")
    quantity: int = Field(1, ge=1, le=5, description="How many units the guest requested.")


class OrderValidationInput(BaseModel):
    items: List[OrderItemInput]
    dietary_preferences: List[str] = Field(
        default_factory=list, description="Dietary preferences that must be honored."
    )


def build_agent(menu_service: MenuService, model_name: str, temperature: float = 0.4) -> AgentExecutor:
    """Instantiate a LangChain tool-calling agent backed by Groq."""

    def _lookup_menu(query: Optional[str], dietary_preferences: List[str], meal_period: Optional[str]) -> str:
        items = menu_service.search_menu(
            query=query, dietary_prefs=dietary_preferences or None, meal_period=meal_period
        )
        return menu_service.describe_items(items)

    def _validate_order(items: List[OrderItemInput], dietary_preferences: List[str]) -> str:
        parsed_items = [(item.name, item.quantity) for item in items]
        result = menu_service.check_order(parsed_items, dietary_prefs=dietary_preferences)

        response_lines = []
        if result.fulfilled_items:
            summary = ", ".join(
                f"{entry['quantity']} x {entry['name']}" for entry in result.fulfilled_items
            )
            response_lines.append(f"Confirmed items: {summary}.")
        if result.missing_items:
            response_lines.append(
                "Missing from menu: " + ", ".join(result.missing_items)
            )
        if result.unavailable_items:
            response_lines.append(
                "Currently unavailable or low stock: " + ", ".join(result.unavailable_items)
            )
        if result.dietary_conflicts:
            response_lines.extend(result.dietary_conflicts)
        if result.estimated_prep_time:
            response_lines.append(f"Longest prep time estimated around {result.estimated_prep_time} minutes.")

        if not response_lines:
            response_lines.append("No order items were validated.")
        return "\n".join(response_lines)

    lookup_tool = StructuredTool.from_function(
        func=_lookup_menu,
        name="menu_lookup",
        description="Use to inspect menu options that satisfy dietary needs or guest cravings.",
        args_schema=MenuLookupInput,
    )
    validate_tool = StructuredTool.from_function(
        func=_validate_order,
        name="order_validation",
        description="Cross-check requested menu items against availability and dietary constraints.",
        args_schema=OrderValidationInput,
    )

    llm = ChatGroq(model=model_name, temperature=temperature)

    prompt = ChatPromptTemplate.from_messages(
        [
            SystemMessage(
                content=(
                    "You are Lumi, the Hotel Aurora room service agent. Your job is to take thoughtful orders, "
                    "anticipate hospitality needs, and proactively clarify ambiguities. "
                    "Always double-check dietary restrictions, allergies, preparation timing, and delivery expectations. "
                    "If the guest request is vague, ask specific follow-up questions. "
                    "Use tools whenever you need concrete menu or availability data. "
                    "Provide concise yet friendly responses and close each interaction by confirming next steps."
                )
            ),
            MessagesPlaceholder(variable_name="chat_history"),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ]
    )

    agent = create_tool_calling_agent(llm, [lookup_tool, validate_tool], prompt)
    return AgentExecutor(agent=agent, tools=[lookup_tool, validate_tool], verbose=False, handle_parsing_errors=True)


class RoomServiceAgent:
    """Convenience wrapper for running the LangChain agent with conversation memory."""

    def __init__(self, menu_service: MenuService, model_name: str = "llama-3.1-70b-versatile") -> None:
        # Try the requested model, fallback to alternatives if it fails
        self.executor = build_agent(menu_service, model_name=model_name)

    def _convert_history(self, history: List[Dict[str, str]]) -> List[BaseMessage]:
        messages: List[BaseMessage] = []
        for turn in history:
            role = turn.get("role")
            content = turn.get("content", "")
            if role == "user":
                messages.append(HumanMessage(content=content))
            elif role == "assistant":
                messages.append(AIMessage(content=content))
        return messages

    def respond(
        self,
        user_message: str,
        history: List[Dict[str, str]],
        guest_profile: Dict[str, Any],
    ) -> str:
        profile_text = (
            f"Guest name: {guest_profile.get('name', 'Unknown')}. "
            f"Room: {guest_profile.get('room', 'N/A')}. "
            f"Dietary preferences: {', '.join(guest_profile.get('dietary_preferences', [])) or 'none stated'}. "
            f"Allergies: {', '.join(guest_profile.get('allergies', [])) or 'none stated'}. "
            f"Delivery window: {guest_profile.get('delivery_time', 'as soon as possible')}."
        )
        enriched_input = f"{profile_text}\nGuest says: {user_message}"
        response = self.executor.invoke(
            {"input": enriched_input, "chat_history": self._convert_history(history)}
        )
        return response["output"]

