import streamlit as st


pages = [
    st.Page("page_1.py", title="간단 조회", icon="🏠", default=True),
    st.Page("page_2.py", title="대화형 챗봇", icon="🗣️"),
]

selected_page = st.navigation(pages)
selected_page.run()
