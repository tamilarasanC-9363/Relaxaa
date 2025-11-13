import streamlit as st
import sqlite3
import re
import os
import bcrypt
import yagmail
import matplotlib.pyplot as plt
from datetime import datetime
from dotenv import load_dotenv
import google.generativeai as genai

# ------------------ CONFIG ------------------
load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

EMAIL_USER = os.getenv("EMAIL_USER")
EMAIL_PASS = os.getenv("EMAIL_PASS")

st.set_page_config(
    page_title="Relaxa – Your Mental Health Companion",
    page_icon="🌸",
    layout="wide",
)

# ------------------ DATABASE ------------------
@st.cache_resource
def get_db():
    conn = sqlite3.connect("relaxa.db", check_same_thread=False)
    conn.execute('''CREATE TABLE IF NOT EXISTS users (
                    username TEXT PRIMARY KEY,
                    email TEXT UNIQUE,
                    password TEXT)''')
    conn.execute('''CREATE TABLE IF NOT EXISTS moods (
                    username TEXT,
                    mood TEXT,
                    sleep_hours INT,
                    incident TEXT,
                    date TEXT)''')
    conn.commit()
    return conn

conn = get_db()
c = conn.cursor()

# ------------------ HELPERS ------------------
def is_strong_password(password):
    return (
        len(password) >= 8
        and re.search(r"[A-Z]", password)
        and re.search(r"[a-z]", password)
        and re.search(r"[0-9]", password)
        and re.search(r"[@$!%*#?&]", password)
    )

def send_reset_email(email, new_password):
    try:
        yag = yagmail.SMTP(EMAIL_USER, EMAIL_PASS)
        yag.send(
            to=email,
            subject="Relaxa Password Reset",
            contents=f"Your new Relaxa password is: {new_password}",
        )
        return True
    except Exception as e:
        st.error(f"Error sending email: {e}")
        return False

def get_ai_response(prompt):
    """Use Google Gemini model to generate advice or conversation."""
    import time
    
    # Simple keyword-based fallback responses
    fallback_responses = {
        "anxious|anxiety|worried|nervous": "I hear you're feeling anxious. Try this: Take a slow, deep breath in for 4 counts, hold for 4, then exhale for 4. Repeat 3 times. You've got this! 🌸💙",
        "sad|depressed|down|lonely": "I'm sorry you're feeling down. Your feelings are valid. Remember, it's okay to not be okay sometimes. Consider reaching out to someone you trust or a mental health professional. You're not alone. 💖",
        "happy|great|excited|wonderful": "That's wonderful! 🎉 I'm so happy for you! Keep embracing those positive vibes and remember this feeling. You deserve all this happiness! ✨😊",
        "angry|mad|frustrated|annoyed": "I understand you're feeling frustrated. Take a moment to breathe. Try counting to 10 slowly, or take a short walk if you can. Your feelings are valid. 🌿",
        "stressed|overwhelmed|pressure": "Feeling stressed is tough. Try breaking tasks into smaller steps. Take short breaks. Remember: one thing at a time. You're stronger than you think! 💪🌸",
        "tired|exhausted|sleepy": "Rest is so important. If you can, try to get some sleep or take a short break. Your body is telling you something. Listen to it. 😴💙"
    }
    
    try:
        # Use gemini-2.0-flash (tested and working)
        model = genai.GenerativeModel("gemini-2.0-flash")
        
        system_prompt = """You are Relaxa, a compassionate mental health companion AI. 
        Analyze the user's feelings and emotions from their message.
        Respond with empathy, validation, and gentle guidance.
        If they mention: stress/anxiety → suggest breathing exercises
        If sad/depressed → offer supportive words and encourage professional help if severe
        If happy → celebrate with them
        If angry → acknowledge feelings and suggest calming techniques
        Keep responses warm, personal, and under 150 words."""
        
        full_prompt = f"{system_prompt}\n\nUser: {prompt}\n\nRelaxaa:"
        
        response = model.generate_content(
            full_prompt,
            generation_config=genai.types.GenerationConfig(
                max_output_tokens=200,
                temperature=0.7,
            )
        )
        return response.text
    except Exception as e:
        error_msg = str(e)
        if "429" in error_msg or "quota" in error_msg.lower() or "exhausted" in error_msg.lower():
            # Use keyword-based fallback
            prompt_lower = prompt.lower()
            for keywords, response in fallback_responses.items():
                if any(word in prompt_lower for word in keywords.split("|")):
                    return f"💭 {response}\n\n*Note: AI is taking a break. This is a simple response, but I'm still here for you!*"
            return "💭 I'm listening. While I process that, remember: You're doing amazing just by reaching out. Take care of yourself today! 🌸\n\n*AI is temporarily unavailable - please try again in a moment.*"
        return f"⚠️ AI Error: {e}"

# ------------------ AUTH ------------------
def hash_password(password):
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt())

def verify_password(password, hashed):
    """Handle both bcrypt and legacy plaintext passwords."""
    try:
        if isinstance(hashed, str):
            hashed = hashed.encode()
        return bcrypt.checkpw(password.encode(), hashed)
    except (ValueError, TypeError):
        return password == hashed  # fallback for old accounts

def create_account(username, email, password):
    try:
        hashed_pw = hash_password(password)
        c.execute("INSERT INTO users (username, email, password) VALUES (?, ?, ?)",
                  (username, email, hashed_pw))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False

def login_user(username, password):
    c.execute("SELECT password FROM users WHERE username=?", (username,))
    result = c.fetchone()
    if not result:
        return False

    stored_pw = result[0]
    if verify_password(password, stored_pw):
        # Auto-upgrade legacy passwords
        if password == stored_pw:
            new_hash = hash_password(password)
            c.execute("UPDATE users SET password=? WHERE username=?", (new_hash, username))
            conn.commit()
        return True
    return False

def reset_password(email):
    c.execute("SELECT * FROM users WHERE email=?", (email,))
    user = c.fetchone()
    if user:
        new_pass = "Relaxa@123"
        hashed_new = hash_password(new_pass)
        c.execute("UPDATE users SET password=? WHERE email=?", (hashed_new, email))
        conn.commit()
        return send_reset_email(email, new_pass)
    return False

# ------------------ DASHBOARD ------------------
def dashboard(username):
    st.sidebar.title("🌿 Relaxa Dashboard")
    page = st.sidebar.radio(
        "Navigate",
        ["💬 AI Chat", "📊 Mood Tracker", "📈 Weekly Trends", "🚪 Logout"]
    )

    if page == "💬 AI Chat":
        st.title(f"💬 Chat with Relaxa AI")
        st.markdown("*Tell me how you're feeling today — I'm here to listen and support you* 💖")

        # Initialize chat history
        if "chat_history" not in st.session_state:
            st.session_state.chat_history = []

        # Display chat history
        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        # User input
        if user_input := st.chat_input("Type your feelings here..."):
            # Add user message
            st.session_state.chat_history.append({"role": "user", "content": user_input})
            with st.chat_message("user"):
                st.markdown(user_input)
                
            # Get AI response
            with st.chat_message("assistant"):
                with st.spinner("Relaxa is thinking..."):
                    ai_response = get_ai_response(user_input)
                    st.markdown(ai_response)
                    st.session_state.chat_history.append({"role": "assistant", "content": ai_response})

        # Clear chat button
        if st.button("🗑️ Clear Chat"):
            st.session_state.chat_history = []
            st.rerun()

    elif page == "📊 Mood Tracker":
        st.title("📊 Daily Mood Log")
        mood = st.selectbox("How are you feeling today?", 
                           ["😊 Happy", "😢 Sad", "😰 Anxious", "😡 Angry", "😴 Tired", "😌 Calm"])
        sleep = st.slider("Hours of sleep last night:", 0, 12, 7)
        incident = st.text_area("Anything significant happen today?")

        if st.button("💾 Save Mood"):
            c.execute("INSERT INTO moods VALUES (?, ?, ?, ?, ?)",
                     (username, mood, sleep, incident, datetime.now().strftime("%Y-%m-%d")))
            conn.commit()
            st.success("✅ Mood saved!")

    elif page == "📈 Weekly Trends":
        st.title("📈 Your Weekly Mood Trends")
        c.execute("SELECT mood, date FROM moods WHERE username=? ORDER BY date DESC LIMIT 7", (username,))
        data = c.fetchall()
        
        if data:
            moods, dates = zip(*data)
            fig, ax = plt.subplots(figsize=(10, 5))
            ax.plot(dates, moods, marker='o', linestyle='-', color='#ff6b9d')
            ax.set_xlabel("Date")
            ax.set_ylabel("Mood")
            ax.set_title("Your Mood Over the Past Week")
            plt.xticks(rotation=45)
            st.pyplot(fig)
        else:
            st.info("📭 No mood data yet. Start tracking to see trends!")

    elif page == "🚪 Logout":
        st.session_state.logged_in = False
        st.session_state.username = None
        st.rerun()

# ------------------ MAIN APP ------------------
def main():
    # Initialize session state
    if "logged_in" not in st.session_state:
        st.session_state.logged_in = False
    if "username" not in st.session_state:
        st.session_state.username = None

    # If logged in, show dashboard
    if st.session_state.logged_in:
        dashboard(st.session_state.username)
        return

    # Landing page
    st.markdown("<h1 style='text-align: center; color: #ff6b9d;'>🌸 Welcome to Relaxa 🌸</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center;'>Your AI-Powered Mental Health Companion</h3>", unsafe_allow_html=True)
    
    tab1, tab2, tab3 = st.tabs(["🔑 Login", "📝 Sign Up", "🔄 Reset Password"])

    # LOGIN TAB
    with tab1:
        st.subheader("Login to Your Account")
        login_username = st.text_input("Username", key="login_user")
        login_password = st.text_input("Password", type="password", key="login_pass")
        
        if st.button("🔓 Login"):
            if login_user(login_username, login_password):
                st.session_state.logged_in = True
                st.session_state.username = login_username
                st.success(f"Welcome back, {login_username}! 🎉")
                st.rerun()
            else:
                st.error("❌ Invalid username or password")

    # SIGNUP TAB
    with tab2:
        st.subheader("Create New Account")
        signup_username = st.text_input("Choose Username", key="signup_user")
        signup_email = st.text_input("Email Address", key="signup_email")
        signup_password = st.text_input("Create Password", type="password", key="signup_pass")
        signup_confirm = st.text_input("Confirm Password", type="password", key="signup_confirm")
        
        st.caption("Password must contain: 8+ chars, uppercase, lowercase, number, special character")
        
        if st.button("✨ Create Account"):
            if not signup_username or not signup_email or not signup_password:
                st.error("❌ All fields are required!")
            elif signup_password != signup_confirm:
                st.error("❌ Passwords don't match!")
            elif not is_strong_password(signup_password):
                st.error("❌ Password is too weak. Follow the requirements above.")
            elif create_account(signup_username, signup_email, signup_password):
                st.success("🎉 Account created! Please log in.")
            else:
                st.error("❌ Username or email already exists")

    # RESET PASSWORD TAB
    with tab3:
        st.subheader("Reset Your Password")
        reset_email = st.text_input("Enter your email", key="reset_email")
        
        if st.button("📧 Send Reset Email"):
            if reset_password(reset_email):
                st.success("✅ New password sent to your email!")
            else:
                st.error("❌ Email not found")

if __name__ == "__main__":
    main()