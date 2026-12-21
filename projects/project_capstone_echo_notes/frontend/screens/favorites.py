import streamlit as st
from frontend.api_calls.favorites import get_favorites, delete_favorite
from frontend.utils.modals import edit_favorite_modal
from frontend.utils.helper_functions import handle_api_errors


def render_favorites(headers):
    """Display favorites for the logged-in user."""    
    
    favorites_response = get_favorites(headers)


    # Evaluate API Response

    if favorites_response["success"] and favorites_response["data"]:  # If there are favorites to display

        genres = sorted({response["genre"] for response in favorites_response["data"]})

        tabs = st.tabs(genres)

        for i, genre in enumerate(genres):  # Generate a tab for each unique genre

            with tabs[i]:

                genre_favorites = [
                    response for response in favorites_response["data"]
                    if response["genre"] == genre
                ]

                cols = st.columns(3)  # 3 column grid display

                for j, favorite in enumerate(genre_favorites):

                    with cols[j % 3]:  # Ensures only three lyric 'cards' per row

                        with st.container(border=True, height=500, width=300):

                            st.markdown(f"### {favorite['song_title']}")
                            st.caption(favorite["artist"])
                            st.text(favorite["lyric"])

                            st.space("small")


                            if favorite["notes"]:
                                st.markdown("#### :violet[Notes]")
                                st.write(favorite["notes"])
                                label = "Edit Notes"

                            else:                                
                                label = "Add Notes"

                            st.space("small")


                            col_update, col_delete = st.columns(2)

                            with col_update:

                                if st.button(label, key=f"edit_{favorite['id']}", type="secondary"):
                                    edit_favorite_modal(headers, favorite)


                            with col_delete:

                                if st.button("Delete", key=f"delete_{favorite['id']}", type="primary"):
                                    
                                    # API Request

                                    with st.spinner(
                                        "Deleting favorite...",
                                        show_time=False
                                    ):                    
                                        delete_favorite_response = delete_favorite(headers, favorite["id"])

                                    
                                    # Evaluate API response

                                    if delete_favorite_response["success"]:
                                        st.toast("Favorite deleted successfully!", icon="✅")                                        
                                        st.rerun()  # Reload favorites

                                    else:
                                        handle_api_errors(delete_favorite_response)


    elif favorites_response["success"] and not favorites_response["data"]:  # If there are no favorites to display
        st.info("*No favorites yet. Query your documents on the Search page and click **Favorite** next to a source lyric to create your first favorite!*")

    else:
        handle_api_errors(favorites_response)
        

    st.space("small")

    if st.button("← Back to Search", key="back_to_search_from_favorites"):
        st.session_state["current_view"] = "search"
        st.rerun()  # Reload to change view