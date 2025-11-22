## Design Overview

### Goals
- Provide an end-to-end hotel room service ordering experience that handles ambiguity, dietary needs, and hotel-style constraints.
- Persist menu data and conversation history in MongoDB.
- Use a Groq-backed agent (via LangChain) with Streamlit UI so hotel teams can operate it from a browser.

### Architecture

```
┌──────────────────────────────────────────────────────┐
│                      Streamlit UI                    │
│  - Sidebar: config + guest profile                   │
│  - Chat surface (multi-turn)                         │
│  - Menu snapshot + conversation playbook             │
└──────────────────────────────────────────────────────┘
                      │
                      ▼
┌──────────────────────────────┐
│   RoomServiceAgent (LLM)     │
│  - LangChain tool-calling    │
│  - Groq (Llama/Mixtral)      │
│  - Tools: menu_lookup,       │
│    order_validation          │
└──────────────────────────────┘
                      │
                      ▼
┌──────────────────────────────┐
│       MenuService            │
│  - Menu search/description   │
│  - Order validation logic    │
└──────────────────────────────┘
                      │
                      ▼
┌──────────────────────────────┐
│       MongoManager           │
│  - MongoDB connection        │
│  - Data seeding (JSON)       │
│  - Menu & interactions col.  │
└──────────────────────────────┘
```

### Data Model

`menu_items` collection
- `name`, `category`, `description`, `price`
- `dietary_tags`, `meal_periods`, `ingredients`
- `inventory`, `max_per_order`, `prep_time_minutes`
- metadata: `available`, `times_ordered`, timestamps

`interactions` collection
- `conversation_id`, `role`, `message`, `timestamp`
- `metadata` (guest profile, validation results, etc.)

### Agent Behaviors
- Built with LangChain's tool-calling agent template.
- Uses two StructuredTool functions:
  1. `menu_lookup`: fetches menu rows filtered by guest intent + dietary needs.
  2. `order_validation`: cross-checks requested quantities vs availability/dietary tags.
- System prompt enforces hospitality tone, clarifying questions, and confirmation of next steps.
- Guest profile context prepended to every user turn to retain constraints.

### Context Retention
- Streamlit session state keeps chat history for on-going dialog.
- MongoDB `interactions` store every turn for future analytics or cold-start resumption.
- Guest profile fields stored per session and injected back into each LLM call.

### Constraint Handling
- Dietary tags enforced by `order_validation`.
- Inventory counts tracked per menu item (auto-seeded from JSON).
- Prep time is estimated based on the slowest requested dish.
- Agent asked to double-check ambiguous or conflicting requests before confirming.

### Deployment & Operations
- App reads `.env` for `GROQ_API_KEY`, `MONGODB_URI`, and DB name; all can be overridden in UI.
- Seeding occurs automatically if the menu collection is empty.
- Streamlit app remains single-file for UI, while logic lives inside `src/`.

### Future Enhancements
- Replace simple prep-time heuristic with kitchen scheduling API.
- Add payment / folio posting integration.
- Record satisfaction surveys post-delivery.

