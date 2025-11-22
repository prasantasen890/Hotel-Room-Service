# Hotel Room Service Agent

Groq-powered Streamlit agent that handles complex hotel room-service orders with MongoDB-backed menus and persistent interaction history.

## Highlights
- 🛎️ **Hospitality-first AI agent**: multi-turn clarifications, empathy, and operational awareness.
- 🧠 **LangChain + Groq**: tool-calling agent uses menu search + order validation tools.
- 🥗 **Dietary + availability checks**: validates against MongoDB menu metadata and inventory.
- 🗂️ **Persistent context**: guest profile + MongoDB interaction logs for analytics and follow-up.
- 🖥️ **Streamlit UI**: sidebar configuration, chat surface, menu snapshot, and example flows.

## Tech Stack
- Python 3.10+
- Streamlit
- MongoDB (menu + interaction history)
- LangChain agent tooling
- Groq API via `langchain-groq`

## Getting Started

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Create `.env` (optional but convenient)**
   ```env
   GROQ_API_KEY=your_groq_key
   MONGODB_URI=mongodb://localhost:27017
   MONGODB_DB_NAME=room_service_agent
   GROQ_MODEL=llama-3.1-70b-versatile
   ```

3. **Set up MongoDB** (choose one option):
   
   **Option A: MongoDB Atlas (Cloud - Recommended, No Installation)** ⭐
   - Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas/register)
   - Create a free account and cluster (M0 tier is free)
   - Get your connection string from "Connect" → "Connect your application"
   - Use format: `mongodb+srv://username:password@cluster.mongodb.net/?retryWrites=true&w=majority`
   - Set `MONGODB_URI` in `.env` or sidebar
   - 📖 **Detailed guide**: See `docs/MONGODB_SETUP.md` for step-by-step instructions
   
   **Option B: Local MongoDB with Docker**
   - Install [Docker Desktop](https://www.docker.com/products/docker-desktop/)
   - Run: `docker run -d -p 27017:27017 --name mongodb mongo:6`
   - Use: `mongodb://localhost:27017`
   
   **Option C: Local MongoDB Installation (Windows)**
   - Download [MongoDB Community Server](https://www.mongodb.com/try/download/community)
   - Install and start MongoDB service
   - Use: `mongodb://localhost:27017`

4. **Test MongoDB Connection (Optional but Recommended)**
   ```bash
   python test_mongodb.py
   ```
   This verifies your MongoDB setup before running the app.

5. **Launch Streamlit**
   ```bash
   streamlit run app.py
   ```

5. **Configure in UI**
   - Paste Groq API key + Mongo URI if not provided via `.env`.
   - Enter guest profile (name, room, dietary preferences, allergies).
   - Start chatting with the agent; menu data seeds automatically from `data/menu_seed.json`.

## How It Works
- `app.py` orchestrates Streamlit UI, sidebar config, and chat interactions.
- `src/database.py` seeds and queries MongoDB collections.
- `src/menu_service.py` holds business logic for lookup + validation.
- `src/agent.py` wires LangChain tool-calling agent with Groq.
- `docs/DESIGN.md` documents architecture and trade-offs.
- `docs/conversation_flows.md` shows example dialogues (required deliverable).

## Sample Conversations
Reference `docs/conversation_flows.md` for 4 detailed scenarios covering ambiguity, allergies, limited stock, and scheduled deliveries. These can be replayed inside the UI to validate behaviors.

## Testing the Agent
- Try vague prompts (“Something cozy but vegan tonight”) to see clarifying questions.
- Order conflicting items (e.g., gluten-free request + truffle fries) to trigger guardrails.
- Submit multi-item orders and confirm prep-time estimates + delivery recap.

## Troubleshooting

### Docker Not Found Error
If you see `docker: The term 'docker' is not recognized`:
- **Solution 1 (Easiest)**: Use MongoDB Atlas cloud (see Option A above) - no installation needed
- **Solution 2**: Install [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop/)
- **Solution 3**: Install MongoDB directly on Windows from [mongodb.com](https://www.mongodb.com/try/download/community)
- **Quick test**: Run `python test_mongodb.py` to verify your MongoDB connection

### MongoDB Connection Issues
- **"Connection refused"**: MongoDB isn't running. Start Docker container or MongoDB service
- **Atlas connection fails**: Check your IP is whitelisted in Atlas Network Access, and credentials are correct
- **First run**: Menu data seeds automatically - wait a few seconds after first connection

### Other Common Issues
- **Missing Groq key**: Provide via `.env` or sidebar; app will not initialize otherwise
- **Model not found (404)**: The app automatically tries fallback models. If all fail, check your API key has access to Groq models. Try: `llama-3.1-70b-versatile`, `llama-3.1-8b-instant`, or `mixtral-8x7b-32768`
- **Rate limit errors**: Groq has rate limits. Try switching to a different model or wait for the limit to reset
- **Tool failures**: The LangChain agent retries and exposes parsing issues within the chat window
- **Import errors**: Run `pip install -r requirements.txt` to ensure all dependencies are installed

## Deliverables Checklist
- ✅ Working Streamlit application (`app.py`)
- ✅ MongoDB-backed menu + interaction logging (`data/`, `src/database.py`)
- ✅ Groq + LangChain agent (`src/agent.py`, `src/menu_service.py`)
- ✅ Design documentation (`docs/DESIGN.md`)
- ✅ 4 conversation flows (`docs/conversation_flows.md`)

## License
For educational use within the AI Engineer assignment context.
