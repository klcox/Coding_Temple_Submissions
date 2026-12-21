import streamlit as st
from frontend.api_calls.ingest_and_rag import ingest_documents, get_stats, get_ai_response
from frontend.api_calls.favorites import get_favorites, add_favorite
from frontend.utils.helper_functions import logout, handle_api_errors, handle_validation_errors


def render_search(headers):
    """Display the sidebar and chat interface."""

    
    # =======
    # SIDEBAR
    # =======


    with st.sidebar:
        st.subheader(f"Logged in as :violet[{st.session_state['username']}]")

        st.space("small")  


        if st.button("🔄 Re-index Documents"):

            with st.spinner(
                "Refreshing documents..",
                show_time=False
            ):                    
                ingest_response = ingest_documents(headers)
    
                    
            # Evaluate API Response
            
            if ingest_response["success"]:
    
                st.toast(ingest_response["data"]["message"], icon="✅")    
                       
            else:
                handle_api_errors(ingest_response)
                st.stop()      
    
        st.space("small")


        st.write("Lyric Storage Details:")
        
        with st.spinner(
            "Gathering stats..",
            show_time=False
        ):                    
            stats_response = get_stats(headers)

                
        # Evaluate API Response
        
        if stats_response["success"]:

            col_left, col_right = st.columns(2)
                
            with col_left:
                st.metric(
                    "Lyric Verses",
                    stats_response["data"]["document_count"]
                )
    
            with col_right:
                st.metric(
                    "Source Files",
                    stats_response["data"]["source_files"]
                )
                    
        else:
            handle_api_errors(stats_response)            
   
        st.divider()


        if st.button("💟 View & Manage Favorites", key="manage_favorites"):
            st.session_state["current_view"] = "favorites"
            st.rerun()  # Reload to change view 

        st.space("small")                                
        
        if st.button("⚙️ Manage Account", key="manage_account"):
            st.session_state["current_view"] = "account"
            st.rerun()  # Reload to change view        
        
        st.divider()

        if st.button("🚪 Logout", key="logout"):
            st.toast("Log out successful!", icon="✅")
            logout()
   

    # =========================
    # LOAD FAVORITES INTO STATE
    # =========================


    if "favorites" not in st.session_state:

        favorites_response = get_favorites(headers)


        # Evaluate API Response

        if favorites_response["success"]:
            st.session_state["favorites"] = {favorite["chunk_id"] for favorite in favorites_response["data"]}

        else:
            handle_api_errors(favorites_response)


    # ==============
    # CHAT INTERFACE
    # ==============


    # ------------
    # CHAT HISTORY
    # ------------


    messages = st.session_state["messages"]


    # Find the last assistant message    

    last_assistant = None

    for message in messages:
        if message["role"] == "assistant":
            last_assistant = message


    # Display

    for message in messages:

        with st.chat_message(message["role"]):

            st.write(message["content"])


            if message is last_assistant:  # Only show favorite buttons on the most recent AI response

                if message.get("sources"):                    

                    with st.expander(f"Sources ({message.get('confidence', 'unknown')} confidence)"): 

                        lyrics_set = set()                       
                            
                        for source in message["sources"]:

                            lyric_key = " ".join(source["text"].lower().split())[:100]
                            
                            if lyric_key not in lyrics_set:  # Only show one iteration of source lyrics which contain similar verses (as they may repeat throughout the song)

                                col_src, col_fav = st.columns([4, 2])
                                
                                with col_src:

                                    st.caption(f"{source['source_file']} (dist: {source['distance']:.3f})")

                                    text = source["text"]
                                    st.text(text[:200] + "..." if len(text) > 200 else text)

                                with col_fav:

                                    source_id = source["chunk_id"]

                                    if st.button("💟 Favorite", key=f"favorite_{source_id}", disabled=source_id in st.session_state.favorites):  # If this lyric has already been favorited and stored in the database, disable the Favorite button

                                        artist = source["artist"]
                                        song_title = source["song_title"]
                                        genre = source["genre"]   

                                        with st.spinner(
                                            "Adding Favorite..",
                                            show_time=False
                                        ):                    
                                            add_fav_response = add_favorite(headers, source_id, artist, song_title, genre, text)


                                        # Evaluate API Response
                                                    
                                        if add_fav_response["success"]:
                                            st.session_state["favorites"].add(source_id)                
                                            st.toast("Favorite Added!", icon="✅")  
                                            st.rerun()
                                                    
                                        else:
                                            handle_api_errors(add_fav_response)

                                lyrics_set.add(lyric_key)


            elif message["role"] == "assistant":  # If not the most recent AI response, only show sources (no Favorite button)

                if message.get("sources"):                    

                    with st.expander("Sources"):

                        lyrics_set = set()

                        for source in message["sources"]:

                            lyric_key = " ".join(source["text"].lower().split())[:100]
                                                        
                            if lyric_key not in lyrics_set:

                                st.caption(f"{source['source_file']} (distance: {source['distance']:.3f})")

                                lyrics_set.add(lyric_key)


    # ----------
    # NEW PROMPT
    # ----------   


    if prompt := st.chat_input("Ask a question about your lyrics..."):

        st.session_state["messages"].append({
            "role": "user", 
            "content": prompt
        })
    
        with st.chat_message("user"):
            st.write(prompt)


        with st.spinner(
            "Thinking..",
            show_time=False
        ):                    
            ai_response = get_ai_response(headers, prompt)


        # Evaluate API Response
                
        if ai_response["success"]:              

            data = ai_response["data"]

            st.session_state["messages"].append({
                "role": "assistant",
                "content": data["answer"],
                "sources": data.get("sources", []),
                "confidence": data.get("confidence", "unknown")
            })

            st.rerun()

        elif ai_response["status_code"] == 422:
             handle_validation_errors(ai_response)

        else:
            handle_api_errors(ai_response)