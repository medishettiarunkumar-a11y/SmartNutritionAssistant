### SMART NUTRITION ASSISTANT v3.2 — Personalized Calorie Tracker + Weekly Meal Planner

import streamlit as st
import os
import re
import math
from dotenv import load_dotenv
import google.generativeai as genai
from PIL import Image

# Cache the Gemini model to avoid re-initializing on every request
@st.cache_resource
def get_gemini_model():
    """Create and cache the Gemini generative model.
    This function is called once per session and the model instance is reused.
    """
    return genai.GenerativeModel("models/gemini-3.5-flash")

# ----------------------------
# Load Environment Variables
# ----------------------------
load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

if not api_key:
    st.error("❌ GOOGLE_API_KEY not found in .env file. Please add it and restart the app.")
    st.stop()

try:
    genai.configure(api_key=api_key)
except Exception as e:
    st.error(f"❌ Failed to configure Gemini API: {e}")
    st.stop()

# ----------------------------
# Session State Initialization
# FIX: Use st.session_state instead of locals() so values
#      persist across Streamlit reruns (button clicks).
# ----------------------------
if "target_calories" not in st.session_state:
    st.session_state.target_calories = None
if "bmi" not in st.session_state:
    st.session_state.bmi = None
if "bmr" not in st.session_state:
    st.session_state.bmr = None

# ----------------------------
# Helper Functions
# ----------------------------
def calculate_bmi(weight, height):
    height_m = height / 100
    return round(weight / (height_m ** 2), 2)

def calculate_bmr(weight, height, age, gender):
    if gender == "Male":
        return round(88.36 + (13.4 * weight) + (4.8 * height) - (5.7 * age), 2)
    else:
        return round(447.6 + (9.2 * weight) + (3.1 * height) - (4.3 * age), 2)

def calorie_goal(bmr, goal, activity_level):
    factors = {
        "Sedentary": 1.2,
        "Lightly Active": 1.375,
        "Moderately Active": 1.55,
        "Very Active": 1.725,
    }
    daily_calories = bmr * factors[activity_level]
    if goal == "Weight Loss":
        daily_calories -= 500
    elif goal == "Weight Gain":
        daily_calories += 500
    return round(daily_calories, 2)

def get_gemini_response(prompt, image_parts, user_input):
    try:
        # Use the cached model instance
        model = get_gemini_model()
        # Prepare contents; only include user_input if provided
        contents = [prompt, image_parts[0]]
        if user_input and user_input.strip():
            contents.append(user_input)
        # Cache the response based on a hash of the inputs to avoid duplicate calls
        @st.cache_data(show_spinner=False)
        def _generate():
            return model.generate_content(contents).text
        return _generate()
    except Exception as e:
        return f"⚠ Error communicating with Gemini API: {str(e)}"

def get_gemini_text_response(prompt):
    try:
        model = get_gemini_model()
        @st.cache_data(show_spinner=False)
        def _generate():
            return model.generate_content(prompt).text
        return _generate()
    except Exception as e:
        return f"⚠ Error communicating with Gemini API: {str(e)}"

def input_image_setup(uploaded_file):
    if uploaded_file is not None:
        bytes_data = uploaded_file.getvalue()
        return [{"mime_type": uploaded_file.type, "data": bytes_data}]
    else:
        raise FileNotFoundError("No file uploaded")

# ----------------------------
# Streamlit Page Setup
# ----------------------------
st.set_page_config(page_title="SMART NUTRITION ASSISTANT", page_icon="🥗", layout="centered")

st.markdown("<h1 style='text-align:center; color:#1b5e20;'>🥗 SMART NUTRITION ASSISTANT</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center; color:#388e3c;'>AI-powered personalized meal and calorie analysis 🌿</p>", unsafe_allow_html=True)

# ----------------------------
# User Info Section
# ----------------------------
st.header("👤 Your Health Profile")

col1, col2 = st.columns(2)
with col1:
    age = st.number_input("Age", min_value=10, max_value=100, value=25)
    gender = st.selectbox("Gender", ["Male", "Female"])
    activity_level = st.selectbox("Activity Level", ["Sedentary", "Lightly Active", "Moderately Active", "Very Active"])
with col2:
    height = st.number_input("Height (cm)", min_value=100, max_value=250, value=170)
    weight = st.number_input("Weight (kg)", min_value=30, max_value=200, value=65)
    goal = st.selectbox("Goal", ["Weight Loss", "Weight Gain", "Maintenance"])

if st.button("🧮 Calculate My Fitness Stats"):
    bmi = calculate_bmi(weight, height)
    bmr = calculate_bmr(weight, height, age, gender)
    target_calories = calorie_goal(bmr, goal, activity_level)

    # FIX: Store in session_state so it persists across reruns
    st.session_state.bmi = bmi
    st.session_state.bmr = bmr
    st.session_state.target_calories = target_calories
    st.session_state.goal = goal
    st.session_state.activity_level = activity_level

    st.success(f"✅ BMI: {bmi} | BMR: {bmr} kcal/day | Daily Calorie Goal: {target_calories} kcal")

    if bmi < 18.5:
        st.info("⚠ You are underweight. Consider a calorie surplus diet.")
    elif 18.5 <= bmi <= 24.9:
        st.success("💪 You are in the healthy range!")
    else:
        st.warning("⚠ You are overweight. Try reducing calorie intake and increasing activity.")

# Show stored stats if already calculated
elif st.session_state.target_calories is not None:
    st.info(f"📊 Current Stats — BMI: {st.session_state.bmi} | BMR: {st.session_state.bmr} kcal/day | Daily Calorie Goal: {st.session_state.target_calories} kcal")

st.markdown("---")

# ----------------------------
# Image Upload Section
# ----------------------------
st.header("📸 Meal Analysis")
input_text = st.text_input("💬 Optional Prompt", placeholder="e.g., Analyze protein content too.")
uploaded_file = st.file_uploader("Upload a food image (jpg, jpeg, png):", type=["jpg", "jpeg", "png"])

if uploaded_file:
    image = Image.open(uploaded_file)
    st.image(image, caption="📷 Uploaded Image", use_container_width=True)

submit = st.button("🍽 Analyze Meal Calories")

# ----------------------------
# AI Analysis
# ----------------------------
nutrition_prompt = """
You are a certified nutritionist. Identify the food items in the image and estimate their calorie values.
Provide results in this format:
1. Item - calories
2. Item - calories
3. ...
Total - total calories (as a single number)
Then suggest whether this meal is balanced and healthy.
"""

if submit:
    if not uploaded_file:
        st.warning("⚠ Please upload an image first.")
    else:
        with st.spinner("🔍 Analyzing your meal..."):
            image_data = input_image_setup(uploaded_file)
            response = get_gemini_response(nutrition_prompt, image_data, input_text)

        st.subheader("🍏 AI Nutrition Report")
        st.markdown(f"<div style='background:#f0fff4;padding:20px;border-radius:12px;color:#1a1a1a;font-size:15px;line-height:1.7;white-space:pre-wrap;'>{response}</div>", unsafe_allow_html=True)

        # FIX: import re moved to top of file
        match = re.search(r"Total\s*[-:]\s*(\d+)", response)
        if match:
            total_cal = int(match.group(1))
            st.markdown("---")
            st.subheader("📊 Comparison with Your Daily Goal")

            # FIX: Use st.session_state instead of locals()
            if st.session_state.target_calories is not None:
                target_calories = st.session_state.target_calories
                percent = (total_cal / target_calories) * 100
                st.progress(min(percent / 100, 1.0))
                st.info(f"This meal provides **{total_cal} kcal**, which is **{percent:.1f}%** of your daily goal ({target_calories} kcal).")

                if percent < 25:
                    st.write("🥗 Light meal — you can eat more today.")
                elif 25 <= percent <= 50:
                    st.write("🍛 Moderate meal — good balance.")
                else:
                    st.write("🍕 Heavy meal — consider lighter meals later.")
            else:
                st.info("💡 Tip: Calculate your fitness stats above to personalize calorie tracking.")
        else:
            st.info("Total calories could not be determined from AI output.")

# ----------------------------
# 🗓️ Weekly Meal Planner Feature
# ----------------------------
st.markdown("---")
st.header("📅 Weekly Meal Planner")

with st.expander("🧘 Generate Your 7-Day Meal Plan"):
    if st.button("📆 Create My Weekly Plan"):
        # FIX: Use st.session_state for goal/activity_level/target_calories
        saved_goal = st.session_state.get("goal", goal)
        saved_calories = st.session_state.target_calories if st.session_state.target_calories else 2000
        saved_activity = st.session_state.get("activity_level", activity_level)

        meal_prompt = f"""
        You are an expert dietitian. Create a 7-day meal plan for a person with:
        - Goal: {saved_goal}
        - Daily Calorie Target: {saved_calories} kcal
        - Activity Level: {saved_activity}

        Each day should have:
        - Breakfast
        - Lunch
        - Dinner
        - Total Calories (approximate)

        Format neatly as:
        Day 1:
        Breakfast - ...
        Lunch - ...
        Dinner - ...
        Total - ...
        """
        with st.spinner("🍱 Generating your 7-day meal plan..."):
            plan_response_text = get_gemini_text_response(meal_prompt)
            st.subheader("🥗 Your Personalized Weekly Plan")
            st.markdown(f"<div style='background:#e8f5e9;padding:20px;border-radius:12px;color:#1a1a1a;font-size:15px;line-height:1.7;white-space:pre-wrap;'>{plan_response_text}</div>", unsafe_allow_html=True)

st.markdown("<br><hr><p style='text-align:center;color:#2e7d32;'>© 2025 Smart Nutrition Assistant 🌱</p>", unsafe_allow_html=True)
