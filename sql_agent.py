import os
import tempfile ## Access enviornment variable and file path
from langchain_groq import ChatGroq
import streamlit as st ## for UI 
from pathlib import Path ## Handles file path
from sqlalchemy import create_engine ## TO create a connection with database
from sqlalchemy import inspect as sa_inspect

from langchain_community.agent_toolkits.sql.base import create_sql_agent ## creates a natural language to sql agent
from langchain_community.utilities import SQLDatabase ## interface to your actual sql database
from langchain_community.callbacks.streamlit import StreamlitCallbackHandler ## Display agent output live in streamlit
from langchain.agents.agent_types import AgentType ## To select agent type

## Heading and titles

st.set_page_config(
    page_title="LangChain : Advanced AI SQL App",
    page_icon="🤖",
    layout="wide",
initial_sidebar_state="expanded"
)

st.title("🤖 LangChain : Advanced AI SQL App")

st.markdown("""
        
            - Use **plain english or urdu** to ask questions about your data.
            - Support both **MySQL** and **SQLite3**
            - No SQL skills required - let the AI handle everything

            """)

## Sidebar has been started
with st.sidebar:
    st.header(" 1️⃣ Database Connection setup", divider="rainbow")
    st.markdown("Select your data source below,Database credentials are handled **securly**")
    DB_MODE = st.radio(
        "Database Type",
        [
            "SQLite3 (.db file : quick, demo, local analysis)",
            "MySQL (remote, enterises, production)",
        ],
    )
    uploaded_db = None
    mysql_host = mysql_port = mysql_user = mysql_password = mysql_db =  None

    if DB_MODE.startswith("SQLite"):
        st.markdown("""
                - upload your own  sqlite.db file 
                - Useful if you recieve other client, offices
                - File remains on our system . never sent to any third party
                """)

        uploaded_db = st.file_uploader("upload.db file",type=["db","sqlite"])
    else:
         
        st.subheader("MySQL Database Credentials")
        #host
        mysql_host = st.text_input("Host", value="127.0.0.1", help="Usually 127.0.0.1(localhost) or server.IP")
        #port
        mysql_port = st.text_input("PORT", value="3306", help="Default port is 3306; confirm with yuor DBA")
        #username
        mysql_user = st.text_input("Username", value="appuser", help="provided by our database admin")
        #password
        mysql_password = st.text_input("Password", type="password", help="never share it on screen")
        #database name
        mysql_db = st.text_input("Database Name", value="student", help="The target db name")


    st.divider()

    st.header(" 2️⃣ AI Model (Groq/Gemma)")
    st.markdown("""
Enter your **Groq API key** below. This key is required to use the Gemma-based model for question → SQL conversion.
- Get a free key at:  https://console.groq.com/playground
- Your data is only used to generate queries; it is not stored.

""")
    
    groq_key = st.text_input("Groq API key", type="password")

    st.divider()
    st.header("3️⃣ Learning and Docs ")
    st.markdown("""
                - Langchain : SQL https://python.langchain.com/docs/integrations/tools/sql_database/
                - Groq Gemma: API https://console.groq.com/playground
                - SQLALchemy : https://docs.sqlalchemy.org/en/20/
                - SQLite3  : https://docs.python.org/3/library/sqlite3.html
                - Streamlit : https://streamlit.io/
                - Data Freelancing 
                - AI + Data Careers 
                """)
    
    st.divider()
    st.markdown("For feedback: email at info@Agent.ai")


if not groq_key:
    st.warning("Please provide your Groq API key in the sidebar to activate AI chat features")
    st.stop()

os.environ["GROQ_API_KEY"] = groq_key 


## 5.DB Connection (robust handling)

connection_success = False
connection_error = ""
sample_tables = []

engine = None
db_uri = None


try:
    ## sqlite mode
    if DB_MODE.startswith("SQLite"):
    ## if user uploaded a db , save it to a temp file; otherwise try to use local student.db
          if uploaded_db is not None:
              t = tempfile.NamedTemporaryFile(delete=False,suffix=".db")
              t.write(uploaded_db.read())
              t.flush()
              t.close()
              db_file_path = t.name
          else:
              default_db = (Path(__file__).parent / "student.db")
              if not default_db.exists():
                   st.warning("No default **student.db** found. Please upload a SQLite .db file.")
                   st.stop()
              db_file_path = str(default_db)

          db_uri = f"sqlite:///{db_file_path}"
          engine = create_engine(db_uri, connect_args={"check_same_thread":False})

          
    # MYSQL Mode
    else:
    # Build a proper mysql uri (string, not a set)
        db_uri = f"mysql+mysqlconnector://{mysql_user}:{mysql_password}@"f"{mysql_host}:{mysql_port}/{mysql_db}"
        engine = create_engine(db_uri,connect_args={"auth_plugin":"mysql_native_password"})

        ## Inspect Tables
        inspector = sa_inspect(engine)
        connection_success = True
        sample_tables = inspector.get_table_names()

except Exception as e:
       connection_success = False
       connection_error = str(e)
       st.error(f" ❌ Database connection failed! Reason:{connection_error}")

if connection_success:
           with st.sidebar:
                st.success (" ✅ Database connection successful ready to chat")
                st.markdown(f" **Detected Table: ** {','.join(sample_tables) if sample_tables else 'No table found.'} ")

## 6. langchain database with cache for effficiency.best practice
@st.cache_resource(ttl=3600)
def get_sql_database(uri:str) -> SQLDatabase:
     return SQLDatabase.from_uri(uri)
     
if not connection_success:
     st.stop()

db = get_sql_database(db_uri)

## 7. LLM & agent setup (Advanced config for powerful ,production-grade apps)

llm = ChatGroq(model_name = "gemma-9b-it", temperature=0, streaming = True)


agent_executor = create_sql_agent(
     llm =llm,
     db=db,
     verbose=True,
     agent_type=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
     handle_parsing_errors=True,

)

## UI : chat + helpers

st.divider()
st.subheader(" 💬 Chat with Database (AI powered)")

col1, col2 = st.columns([1,2])

with col1:
     if st.button("Show All Table names"):
         st.info(f"Tables: {','.join(sample_tables) if sample_tables else 'No Table found.'}")

with col2:
     sample_query = st.text_input(
          "Sample Query (you can use,edit, or get ideas from this:)",
          value= "Show all students with marks > 80",
          help= "Try: 'Total students in karachi?', 'How many students passed?' , 'List of girls who scared above 85'.",)
     

     if st.button('Send Sample Query'):
          st.session_state["chat_input"] = sample_query


st.markdown(" **Pro Tip:** You can ask in English or Roman Urdu e.g: 'Multan ke tamam students dikhao'. ")

if st.checkbox("Show Database schema (Tables & Columns)", value=False):
     try:
          inspector = sa_inspect(engine)
          schema = {t:[c["name"] for c in inspector.get_coulmns(t)] for t in sample_tables}
          st.json(schema)
          
     except Exception as e:
          st.error("Schema extraction failed:{e}")

## chat history init/clear

if "messages" not in st.session_state or st.sidebar.button(
     "Clear History", help=" Wipes entire chat history for privacy or new session"):
     st.session_state["messages"] = [
          {"role":"assistant", "content":"Welcome! please ask any question about your database."}
     ]

## Render the previous messages
for msg in st.session_state["messages"]:
     st.chat_message(msg["role"]).write(msg["content"])

## input for new query
query = st.chat_input("Ask yuor question about the database....", key="chat_input")

if query:
     st.session_state["messages"].append({"role":"user","content":query})
     st.chat_message("user").write(query)

     with st.chat_message("assistant"):
          callback = StreamlitCallbackHandler(st.container())
          #Note: invoke return a dict with "output" for Agentexecutor, or a string for some versions.
          result= agent_executor.invoke({"input":query},config={"callbacks":[callback]})
          answer = result["output"] if isinstance(result,dict) and "output" in result else str(result)
          st.write(answer)
          st.session_state["messages"].append({"role":"assistant","content":answer})






