from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Dict, List

import streamlit as st
from dotenv import load_dotenv
from pymongo.errors import PyMongoError

from src.agent import RoomServiceAgent
from src.database import MongoManager
from src.menu_service import MenuService

load_dotenv()

st.set_page_config(page_title="Hotel Room Service Agent", page_icon="🛎️", layout="wide")


def init_state() -> None:
    defaults = {
        "chat_history": [],
        "conversation_id": str(uuid.uuid4()),
        "guest_profile": {
            "name": "",
            "room": "",
            "dietary_preferences": [],
            "allergies": [],
            "delivery_time": "As soon as possible",
        },
        "services_ready": False,
        "connection_error": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def build_services() -> None:
    api_key = st.session_state.get("groq_api_key") or os.getenv("GROQ_API_KEY")
    mongo_uri = st.session_state.get("mongo_uri") or os.getenv("MONGODB_URI", "mongodb://localhost:27017")
    db_name = st.session_state.get("mongo_db", os.getenv("MONGODB_DB_NAME", "room_service_agent"))
    model = st.session_state.get("groq_model") or os.getenv("GROQ_MODEL", "llama-3.1-70b-versatile")

    if not api_key:
        st.session_state.connection_error = "Missing Groq API key. Provide it in the sidebar."
        st.session_state.services_ready = False
        return

    os.environ["GROQ_API_KEY"] = api_key

    try:
        mongo = MongoManager(mongo_uri, db_name, seed_path=str(Path("data/menu_seed.json")))
        menu_service = MenuService(mongo)
        
        # Try to initialize agent with fallback models
        agent = None
        fallback_models = [model, "llama-3.1-70b-versatile", "llama-3.1-8b-instant", "mixtral-8x7b-32768"]
        
        for attempt_model in fallback_models:
            try:
                agent = RoomServiceAgent(menu_service, model_name=attempt_model)
                if attempt_model != model:
                    st.warning(f"⚠️ Model '{model}' not available. Using '{attempt_model}' instead.")
                break
            except Exception as model_exc:
                if "NotFound" in str(model_exc) or "404" in str(model_exc) or "not found" in str(model_exc).lower():
                    continue  # Try next model
                else:
                    raise  # Re-raise if it's a different error
        
        if agent is None:
            raise Exception(f"Could not initialize with any model. Tried: {', '.join(fallback_models)}")
            
    except PyMongoError as exc:
        st.session_state.connection_error = f"MongoDB error: {exc}"
        st.session_state.services_ready = False
        return
    except Exception as exc:
        error_msg = str(exc)
        if "NotFound" in error_msg or "404" in error_msg or "not found" in error_msg.lower():
            st.session_state.connection_error = (
                f"Groq model '{model}' not found. "
                f"Try: llama-3.1-70b-versatile, llama-3.1-8b-instant, or mixtral-8x7b-32768"
            )
        else:
            st.session_state.connection_error = f"Failed to initialize agent: {exc}"
        st.session_state.services_ready = False
        return

    st.session_state.mongo = mongo
    st.session_state.menu_service = menu_service
    st.session_state.agent = agent
    st.session_state.connection_error = None
    st.session_state.services_ready = True


def render_sidebar() -> None:
    with st.sidebar:
        st.header("Configuration")
        st.session_state.groq_api_key = st.text_input(
            "Groq API Key", value=os.getenv("GROQ_API_KEY", ""), type="password"
        )
        
        # Model selection (ordered by performance and availability)
        available_models = [
            "llama-3.1-70b-versatile",  # Best performance, versatile
            "llama-3.1-8b-instant",    # Fast, good for quick responses
            "mixtral-8x7b-32768",      # High context window
            "llama-3-70b-8192",        # Alternative option
        ]
        default_model = os.getenv("GROQ_MODEL", "llama-3.1-70b-versatile")
        default_idx = available_models.index(default_model) if default_model in available_models else 0
        st.session_state.groq_model = st.selectbox(
            "Groq Model",
            options=available_models,
            index=default_idx,
            help="Select the Groq model. llama-3.1-70b-versatile offers the best performance. llama-3.1-8b-instant is faster for quick responses."
        )
        
        st.session_state.mongo_uri = st.text_input(
            "MongoDB URI", value=os.getenv("MONGODB_URI", "mongodb://localhost:27017")
        )
        st.session_state.mongo_db = st.text_input(
            "Database Name", value=os.getenv("MONGODB_DB_NAME", "room_service_agent")
        )
        if st.button("Apply configuration", use_container_width=True):
            st.session_state.services_ready = False
            build_services()

        st.markdown("---")
        st.subheader("Guest profile")
        st.session_state.guest_profile["name"] = st.text_input("Guest name", value=st.session_state.guest_profile["name"])
        st.session_state.guest_profile["room"] = st.text_input(
            "Room number", value=st.session_state.guest_profile["room"]
        )
        st.session_state.guest_profile["dietary_preferences"] = st.multiselect(
            "Dietary preferences",
            options=["vegan", "vegetarian", "gluten-free", "dairy-free", "keto", "nut-free"],
            default=st.session_state.guest_profile["dietary_preferences"],
        )
        st.session_state.guest_profile["allergies"] = st.text_input(
            "Allergies (comma separated)",
            value=", ".join(st.session_state.guest_profile["allergies"]),
            help="Enter specific allergens such as shellfish, peanuts, sesame.",
        ).split(",")
        st.session_state.guest_profile["allergies"] = [
            allergy.strip() for allergy in st.session_state.guest_profile["allergies"] if allergy.strip()
        ]
        st.session_state.guest_profile["delivery_time"] = st.text_input(
            "Delivery window", value=st.session_state.guest_profile["delivery_time"]
        )
        if st.button("Reset conversation", use_container_width=True):
            st.session_state.chat_history = []
            st.session_state.conversation_id = str(uuid.uuid4())


def chat_interface() -> None:
    st.title("🛎️ Aurora Hotel Room Service Agent")
    st.caption("Context-aware agent that uses MongoDB-backed menus and Groq reasoning.")

    if st.session_state.connection_error:
        st.error(st.session_state.connection_error)
        st.stop()

    if not st.session_state.services_ready:
        st.info("Configure credentials in the sidebar and click 'Apply configuration' to get started.")
        st.stop()

    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_message = st.chat_input("Tell me what you'd like to order...")
    if not user_message:
        return

    new_turn = {"role": "user", "content": user_message}
    st.session_state.chat_history.append(new_turn)
    st.session_state.mongo.log_interaction(
        conversation_id=st.session_state.conversation_id,
        role="user",
        message=user_message,
        metadata={"guest_profile": st.session_state.guest_profile},
    )

    with st.chat_message("user"):
        st.markdown(user_message)

    with st.chat_message("assistant"):
        with st.spinner("Checking menu and constraints..."):
            try:
                response = st.session_state.agent.respond(
                    user_message,
                    history=st.session_state.chat_history[:-1],
                    guest_profile=st.session_state.guest_profile,
                )
                st.markdown(response)
                st.session_state.chat_history.append({"role": "assistant", "content": response})
                st.session_state.mongo.log_interaction(
                    conversation_id=st.session_state.conversation_id,
                    role="assistant",
                    message=response,
                    metadata={},
                )
            except Exception as e:
                error_msg = str(e)
                error_type = type(e).__name__
                
                # Handle quota/rate limit errors
                if "ResourceExhausted" in error_type or "429" in error_msg or "quota" in error_msg.lower() or "rate limit" in error_msg.lower():
                    st.error("""
                    ⚠️ **API Rate Limit Exceeded**
                    
                    You've reached your Groq API rate limit. Here's what you can do:
                    
                    1. **Switch Model**: Try a different model from the sidebar dropdown:
                       - `llama-3.1-8b-instant` (faster, may have different rate limits)
                       - `llama-3.1-70b-versatile` (best performance)
                       - `mixtral-8x7b-32768` (alternative option)
                       Then click "Apply configuration"
                    
                    2. **Wait**: Rate limits reset periodically
                    
                    3. **Check Usage**: Visit [Groq Console](https://console.groq.com/) to check your usage
                    
                    **Current Model**: The error shows you're using a model that may have reached its rate limit.
                    """)
                    # Add error to history so user knows what happened
                    error_response = "I apologize, but I'm currently unable to process requests due to API rate limits. Please try switching to a different model or wait for the rate limit to reset."
                    st.session_state.chat_history.append({"role": "assistant", "content": error_response})
                    
                # Handle model not found errors
                elif "NotFound" in error_type or "404" in error_msg or "not found" in error_msg.lower():
                    st.error(f"""
                    ❌ **Model Not Found**
                    
                    The selected Groq model is not available. Please:
                    
                    1. Go to the sidebar
                    2. Select a different model from the dropdown (try `llama-3.1-70b-versatile` or `llama-3.1-8b-instant`)
                    3. Click "Apply configuration"
                    """)
                    st.session_state.services_ready = False
                    error_response = "I apologize, but the selected AI model is not available. Please configure a different model in the sidebar."
                    st.session_state.chat_history.append({"role": "assistant", "content": error_response})
                    
                # Handle authentication errors
                elif "PermissionDenied" in error_type or "401" in error_msg or "403" in error_msg or "invalid" in error_msg.lower() and "key" in error_msg.lower():
                    st.error("""
                    🔑 **Authentication Error**
                    
                    There's an issue with your Groq API key. Please:
                    
                    1. Check that your API key is correct in the sidebar
                    2. Verify the key has access to Groq API
                    3. Get a new key from [Groq Console](https://console.groq.com/keys) if needed
                    """)
                    st.session_state.services_ready = False
                    error_response = "I apologize, but there's an authentication issue. Please check your API key in the sidebar."
                    st.session_state.chat_history.append({"role": "assistant", "content": error_response})
                    
                # Handle other errors
                else:
                    st.error(f"""
                    ❌ **An Error Occurred**
                    
                    Error type: `{error_type}`
                    
                    Error message: `{error_msg[:500] if len(error_msg) > 500 else error_msg}`
                    
                    Please try:
                    - Refreshing the page
                    - Checking your API key and model selection
                    - Reviewing the error details above
                    """)
                    error_response = f"I encountered an error: {error_type}. Please check the error message above for details."
                    st.session_state.chat_history.append({"role": "assistant", "content": error_response})


def show_menu_snapshot() -> None:
    if not st.session_state.get("services_ready"):
        return
    with st.expander("Quick menu snapshot"):
        items = st.session_state.menu_service.search_menu()
        if not items:
            st.write("Menu is empty. Seed data is expected to load on first run.")
            return
        display = [
            {
                "Name": item["name"],
                "Category": item["category"],
                "Price": item["price"],
                "Dietary": ", ".join(item.get("dietary_tags", [])),
                "Meal periods": ", ".join(item.get("meal_periods", [])),
                "Inventory": item.get("inventory", "N/A"),
            }
            for item in items
        ]
        st.dataframe(display, width='stretch', hide_index=True)


def show_examples() -> None:
    flows_path = Path("docs/conversation_flows.md")
    if flows_path.exists():
        with st.expander("Conversation playbook"):
            st.markdown(flows_path.read_text(encoding="utf-8"))


def main() -> None:
    init_state()
    if not st.session_state.services_ready:
        build_services()
    render_sidebar()
    chat_interface()
    show_menu_snapshot()
    show_examples()


if __name__ == "__main__":
    main()