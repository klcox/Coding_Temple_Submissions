import streamlit as st
from frontend.api_calls.favorites import edit_favorite
from frontend.api_calls.user import update_profile, deactivate_account
from frontend.utils.helper_functions import logout, handle_validation_errors, handle_api_errors, validate_email, validate_password


@st.dialog("Edit Notes for This Lyric", width="medium")
def edit_favorite_modal(headers: dict, favorite: dict):
    """Modal to edit notes for a favorited lyric. Runs when the 'Add (Edit) Notes' button is clicked from the Favorites screen."""

    col_existing, col_new = st.columns(2)

    with col_existing:  # Display current favorite notes        

        st.markdown(f"**:violet[Current Notes]**")

        if favorite["notes"]:
            st.write(favorite["notes"])

        else:
            st.markdown("*No notes for this lyric*")

        
    with col_new:

        with st.form("edit_favorite_form"):
        
            edited_notes = st.text_area(
                "New Notes",
                value=favorite["notes"] or "",             
                height=150,
                key=f"notes_{favorite['id']}"
            )
            st.caption("*Max 2000 characters*")

            submitted_edits = st.form_submit_button("Save", key="edit_favorite_submit", width="stretch")
                       
                       
            if submitted_edits:  # If submit button is clicked

                notes = edited_notes.strip()

                # Validation
                
                if notes and len(notes) > 2000:  # Only validate notes if provided
                    st.error("Notes cannot exceed 2000 characters.")


                # API Request
                
                else:
                             
                    with st.spinner(
                        "Updating notes...",
                        show_time=False
                    ):                
                        edit_favorite_response = edit_favorite(headers, favorite["id"], notes)
    
    
                    # Evaluate API Response
    
                    if edit_favorite_response["success"]:
                        st.toast("Notes updated successfully!", icon="✅")                                    
                        st.rerun()  # Reload favorites
    
                    elif edit_favorite_response["status_code"] == 422:
                        handle_validation_errors(edit_favorite_response)
    
                    else:
                        handle_api_errors(edit_favorite_response)


@st.dialog("Update Your Account")
def update_profile_modal(headers: dict):
    """Modal to update a user's email or password. Runs when the 'Update Profile' button is clicked from the Account Management screen."""

    with st.form("update_profile_form"):

        st.caption("You may update your email address, password, or both.")

        new_email = st.text_input("Email", type="email", placeholder="")
        st.caption("*If included, email must be between 7 and 100 characters.*")

        new_password = st.text_input("Password", type="password")
        st.caption("*If included, password must be between 8 and 200 characters.*")

        confirm_password_update = st.text_input("Confirm New Password", type="password")
        submitted_profile = st.form_submit_button("Submit", key="update_profile_submit", width="stretch")
    
        
        if submitted_profile:  # If submit button is clicked

            # Validation

            email_error = validate_email(new_email) if new_email else None  # Only validate email if provided

            password_error = validate_password(new_password, confirm_password_update) if new_password else None  # Only validate password if provided
            
            if email_error:
                st.error(email_error)

            elif password_error:
                st.error(password_error)

            elif not new_email and not new_password:  # If both fields are empty
                st.warning("Please provide at least one update.")


            # API Request

            else:
                profile_updates = {}  # Only include submitted fields

                if new_email:
                    profile_updates["email"] = new_email.strip()
                
                if new_password:
                    profile_updates["password"] = new_password  


                with st.spinner(
                    "Updating profile...",
                    show_time=False
                ):                
                    update_profile_response = update_profile(headers, profile_updates)

                
                # Evaluate API Response
                
                if update_profile_response["success"]:
                    st.toast("Profile updated successfully!", icon="✅")
                    st.session_state["profile"] = update_profile_response["data"]                                      
                    st.rerun()  # Reload profile display

                elif update_profile_response["status_code"] == 422:
                    handle_validation_errors(update_profile_response)

                else:
                    handle_api_errors(update_profile_response) 


@st.dialog("❗ Delete Account")
def delete_account_modal(headers: dict):
    """Modal to confirm a user's request to delete their account. Runs when the 'Delete Account' button is clicked from the Account Management screen."""
    
    st.error(
        "Are you sure you want to delete your account?  \n"
        "**This action cannot be undone.**"
    )

    col_cancel, col_delete = st.columns(2)

    with col_cancel:
        if st.button("Cancel", key="cancel_delete", width="stretch"):
            st.rerun()  # Close dialog box and refresh the Account Management screen

    with col_delete:
        if st.button("Delete Account", type="primary", key="delete_account_submit", width="stretch"):

            # API Request
            
            with st.spinner(
                "Deleting account...",
                show_time=False
            ):
                deactivate_response = deactivate_account(headers)
                

            # Evaluate API Response
            
            if deactivate_response["success"]:
                st.toast("Account deleted successfully!", icon="✅")
                logout()

            else:
                handle_api_errors(deactivate_response)