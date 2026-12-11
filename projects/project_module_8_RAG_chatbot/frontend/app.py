import os
import streamlit as st
import requests


API_URL = os.environ.get("API_URL", "http://backend:8000")

st.set_page_config(
    page_title="RAG Assistant", 
    page_icon="🤖", 
    layout="wide"

)


# =======
# SIDEBAR
# =======


with st.sidebar:

    st.title("🤖 RAG Assistant")

    try:
        health = requests.get(f"{API_URL}/health", timeout=60).json()

        st.success(f"API: Connected")
        st.write(f"Ollama: {health.get('ollama_status', 'unknown')}")        

    except:
        st.error("API not available")

    st.divider()


    if st.button("🔄 Re-index Documents"):

        try:
            ingest_response = requests.post(f"{API_URL}/ingest")

            ingest_response.raise_for_status()

            st.success(ingest_response.json().get("message", "Done"))

        except requests.RequestException as err:
            st.error(f"Ingestion failed: {err}")

            if err.response is not None:
                st.code(err.response.text)

        except Exception as err:
            st.error(f"Unexpected error: {err}")        

    st.divider()
    
                            
    st.write("Database Details:")
    
    try:
        stats_response = requests.get(f"{API_URL}/stats")

        stats_response.raise_for_status()

        stats = stats_response.json()

        col_left, col_right = st.columns(2)

        with col_left:
            st.metric(
                "Documents (Chunks)",
                stats["document_count"]
            )

        with col_right:
            st.metric(
                "Source Files",
                stats["source_files"]
            )

    except requests.RequestException as err:
        st.error(f"Could not retrieve database statistics: {err}")


# ==============
# CHAT INTERFACE
# ==============


st.title("Ask About Your Documents")


if "messages" not in st.session_state:
    st.session_state["messages"] = []


for message in st.session_state["messages"]:

    with st.chat_message(message["role"]):
        st.write(message["content"])

        if message.get("sources"):

            with st.expander("Sources"):
                for source in message["sources"]:
                    st.caption(f"{source['source_file']} (distance: {source['distance']:.3f})")


if prompt := st.chat_input("Ask a question about your documents..."):

    st.session_state["messages"].append({"role": "user", "content": prompt})

    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):

            try:
                ask_response = requests.post(f"{API_URL}/ask", json={"question": prompt})

                ask_response.raise_for_status()


                data = ask_response.json()              
                st.write(data["answer"])


                sources = data.get("sources", [])

                if sources:
                    with st.expander(f"Sources ({data.get('confidence', 'unknown')} confidence)"):
                        for source in sources:
                            st.caption(f"{source['source_file']} (dist: {source['distance']:.3f})")
                            st.write(source['text'][:200] + "...")


                st.session_state["messages"].append({
                    "role": "assistant",
                    "content": data["answer"],
                    "sources": sources
                })

            except Exception as err_msg:
                st.error(f"Error: {str(err_msg)}")