import streamlit as st
from frontend.screens.welcome import render_welcome
from frontend.screens.login import render_login
from frontend.screens.register import render_register
from frontend.screens.account import render_account
from frontend.screens.search import render_search
from frontend.screens.favorites import render_favorites


# ===========
# PAGE CONFIG
# ===========


st.set_page_config(
    page_title="Echo Note",
    page_icon="🎵",
    layout="wide"   
)


# ===============
# STATE VARIABLES
# ===============


defaults = {
    "token_type": None,
    "access_token": None,
    "username": None,
    "current_view": "welcome",
    "messages": [],
    "favorites": set(),
    "current_answer": None,
    "current_sources": [],
    "current_confidence": "unknown",
    "profile": None
}

for key, value in defaults.items():  # Initialize only the values that are not already established in state
    if key not in st.session_state:
        st.session_state[key] = value


if st.session_state["access_token"]:  # If the user is logged in, store their auth headers in state for reusability
    headers = {
        "Authorization": f"{st.session_state['token_type']} {st.session_state['access_token']}",
    }


# =====
# TITLE
# =====


if st.session_state["current_view"] in ["welcome", "login", "register"]:

    st.markdown(
        '''
            # Welcome to :violet[Echo Note]
            ## *Query, search, and save your favorite song lyrics*
        ''',
        text_alignment="center"
    )    
   
elif st.session_state["current_view"] == "search":
    st.title(
        "Query and Search Your Song Lyrics",
        text_alignment="center"
    )

elif st.session_state["current_view"] == "favorites":
    st.title(
        "Your Favorite Lyrics",
        text_alignment="center"
    )

else:
    st.title(
        "Manage Your Account",
        text_alignment="center"
    )

st.space("small")


# ==========
# NAVIGATION
# ==========


if st.session_state["current_view"] == "welcome":
    render_welcome()


if st.session_state["current_view"] == "login":
    render_login()
    

if st.session_state["current_view"] == "register":
    render_register()
    

if st.session_state["current_view"] == "account":
    render_account(headers)


if st.session_state["current_view"] == "search": 
    render_search(headers)


if st.session_state["current_view"] == "favorites": 
    render_favorites(headers)