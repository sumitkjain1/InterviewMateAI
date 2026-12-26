
import io
import re
import streamlit as st
from pypdf import PdfReader
from supabase import create_client

# --------------------------------------------------
# INTERVIEWMATE AI
# Supabase authentication + permanent interview storage
# --------------------------------------------------

st.set_page_config(
    page_title="InterviewMate AI",
    page_icon="🎯",
    layout="centered",
)

# --------------------------------------------------
# AUTHENTICATION SESSION
# --------------------------------------------------

if "user" not in st.session_state:
    st.session_state.user = None

if "access_token" not in st.session_state:
    st.session_state.access_token = None

if "refresh_token" not in st.session_state:
    st.session_state.refresh_token = None


def get_supabase():
    return create_client(
        st.secrets["SUPABASE_URL"],
        st.secrets["SUPABASE_KEY"]
    )


def clear_login():
    st.session_state.user = None
    st.session_state.access_token = None
    st.session_state.refresh_token = None


def get_user_id():
    user = st.session_state.user

    if isinstance(user, dict):
        return user.get("id")

    return getattr(user, "id", None)


# Connect to Supabase
try:
    supabase = get_supabase()

except Exception as error:
    st.error(
        "Could not connect to Supabase. "
        "Please check your Streamlit secrets configuration."
    )
    st.stop()


# Restore authenticated session
if (
    st.session_state.access_token
    and st.session_state.refresh_token
):
    try:
        auth_response = supabase.auth.set_session(
            st.session_state.access_token,
            st.session_state.refresh_token
        )

        if auth_response.session:
            st.session_state.access_token = (
                auth_response.session.access_token
            )

            st.session_state.refresh_token = (
                auth_response.session.refresh_token
            )

            st.session_state.user = auth_response.user

    except Exception:
        clear_login()


# --------------------------------------------------
# LOGIN AND REGISTRATION
# --------------------------------------------------

if st.session_state.user is None:

    st.title("🎯 InterviewMate AI")
    st.subheader("Your Personal Interview Coach")

    st.write(
        "Create your student account or log in "
        "to begin practising for interviews."
    )

    login_tab, signup_tab = st.tabs(
        ["Student Login", "Create Account"]
    )

    # LOGIN
    with login_tab:

        st.subheader("Welcome Back")

        with st.form("login_form"):

            login_email = st.text_input(
                "Email Address"
            )

            login_password = st.text_input(
                "Password",
                type="password"
            )

            login_submit = st.form_submit_button(
                "Login",
                type="primary",
                use_container_width=True
            )

        if login_submit:

            if not login_email.strip() or not login_password:

                st.warning(
                    "Please enter your email and password."
                )

            else:

                try:
                    response = supabase.auth.sign_in_with_password(
                        {
                            "email": login_email.strip(),
                            "password": login_password
                        }
                    )

                    if response.session:

                        st.session_state.user = response.user

                        st.session_state.access_token = (
                            response.session.access_token
                        )

                        st.session_state.refresh_token = (
                            response.session.refresh_token
                        )

                        st.success("Login successful!")

                        st.rerun()

                    else:
                        st.error(
                            "Login could not be completed."
                        )

                except Exception as error:

                    st.error(f"Login failed: {error}")

    # SIGNUP
    with signup_tab:

        st.subheader("Create Your Student Account")

        with st.form("signup_form"):

            signup_email = st.text_input(
                "Email Address",
                key="signup_email"
            )

            signup_password = st.text_input(
                "Create Password",
                type="password",
                key="signup_password"
            )

            confirm_password = st.text_input(
                "Confirm Password",
                type="password"
            )

            signup_submit = st.form_submit_button(
                "Create Account",
                type="primary",
                use_container_width=True
            )

        if signup_submit:

            if not signup_email.strip():

                st.warning("Please enter your email address.")

            elif len(signup_password) < 8:

                st.warning(
                    "Your password must contain at least 8 characters."
                )

            elif signup_password != confirm_password:

                st.warning("Your passwords do not match.")

            else:

                try:
                    response = supabase.auth.sign_up(
                        {
                            "email": signup_email.strip(),
                            "password": signup_password
                        }
                    )

                    if response.session:

                        st.session_state.user = response.user

                        st.session_state.access_token = (
                            response.session.access_token
                        )

                        st.session_state.refresh_token = (
                            response.session.refresh_token
                        )

                        st.success("Your account has been created!")

                        st.rerun()

                    else:

                        st.success(
                            "Account created! Please check your email "
                            "for verification, then log in."
                        )

                except Exception as error:

                    st.error(f"Supabase error: {error}")

    st.divider()

    st.caption("InterviewMate AI | Secure Student Login")

    st.stop()


# --------------------------------------------------
# AUTHENTICATED STUDENT AREA
# --------------------------------------------------

st.title("🎯 InterviewMate AI")

st.subheader("Your Personal Interview Coach")

student_email = getattr(
    st.session_state.user,
    "email",
    "Student"
)

st.write(f"Welcome, **{student_email}**")

if st.button("Log Out"):

    try:
        supabase.auth.sign_out()

    except Exception:
        pass

    clear_login()

    st.rerun()


st.divider()

st.write(
    "Upload your resume, choose your target job role, "
    "and practise interview answers with guided feedback."
)

st.info(
    "Demo mode is active. Questions and feedback use "
    "built-in practice logic, not a live AI model."
)


# --------------------------------------------------
# INTERVIEW SESSION STATE
# --------------------------------------------------

defaults = {
    "started": False,
    "interview_id": None,
    "resume_text": "",
    "resume_name": "",
    "role": "",
    "experience": "",
    "difficulty": "Medium",
    "messages": [],
    "report": None,
    "question_number": 0,
    "current_question": "",
    "answers": [],
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# --------------------------------------------------
# DEMO QUESTION LOGIC
# --------------------------------------------------

def make_question(role, number, resume_text):

    role_lower = role.lower()

    questions = [
        f"Please introduce yourself and explain why you are interested in the {role} role.",

        f"What skills or experience would help you succeed as a {role}?",

        "Tell me about a project, task, or achievement you are particularly proud of.",

        "Describe a challenge you faced and explain how you approached solving it.",

        f"If you joined as a {role}, what would you focus on learning during your first few months?",

        "Tell me about a time you received feedback. How did you use it?",
    ]

    if (
        "software" in role_lower
        or "developer" in role_lower
        or "engineer" in role_lower
    ):

        questions[1] = (
            "Which programming languages or technical tools "
            "have you used, and what have you built with them?"
        )

        questions[3] = (
            "Describe a technical problem you encountered "
            "and the steps you took to debug or solve it."
        )

    elif "market" in role_lower or "sales" in role_lower:

        questions[1] = (
            "How would you understand a customer's needs "
            "and explain the value of a product?"
        )

        questions[3] = (
            "Tell me about a time you persuaded someone "
            "or handled a difficult customer situation."
        )

    elif "design" in role_lower:

        questions[1] = (
            "How do you turn a user need into a design solution?"
        )

        questions[3] = (
            "Describe a design decision you made "
            "and how you evaluated whether it worked."
        )

    return questions[(number - 1) % len(questions)]


# --------------------------------------------------
# ANSWER EVALUATION
# --------------------------------------------------

def evaluate_answer(answer):

    words = re.findall(r"\b[\w'-]+\b", answer)

    word_count = len(words)

    sentences = [
        s for s in re.split(r"[.!?]+", answer)
        if s.strip()
    ]

    strengths = []
    improvements = []

    if word_count >= 40:

        strengths.append(
            "You provided enough detail to begin explaining your thinking."
        )

    elif word_count >= 15:

        strengths.append(
            "You gave a relevant starting point."
        )

        improvements.append(
            "Add more detail so the interviewer can understand your contribution."
        )

    else:

        improvements.append(
            "Develop your answer with more explanation and a specific example."
        )

    example_terms = [
        "for example",
        "such as",
        "when I",
        "I worked",
        "I created",
        "I built",
        "I led"
    ]

    if any(term in answer.lower() for term in example_terms):

        strengths.append(
            "You included an example or described an action."
        )

    else:

        improvements.append(
            "Include a real example: explain the situation, "
            "what you did, and the result."
        )

    if len(sentences) >= 2:

        strengths.append(
            "Your answer has more than one idea or sentence."
        )

    else:

        improvements.append(
            "Organise the answer into a few clear sentences."
        )

    if not improvements:

        improvements.append(
            "Make the result of your example more specific "
            "and measurable where possible."
        )

    return strengths, improvements, word_count


# --------------------------------------------------
# PRACTICE REPORT
# --------------------------------------------------

def build_report(answers, role):

    if not answers:

        return (
            "No answers were submitted, so there is not enough "
            "material for a practice report."
        )

    total_words = sum(
        item["word_count"] for item in answers
    )

    average_words = round(
        total_words / len(answers)
    )

    lines = [

        f"## Practice report: {role}",

        f"**Answers submitted:** {len(answers)}",

        f"**Average answer length:** {average_words} words",

        "",

        "### What went well",

        "- You completed a practice interview and submitted answers.",

        "- Review the individual feedback above to identify patterns.",

        "",

        "### Areas to improve",

        "- Use Situation, Task, Action, Result (STAR) when describing experiences.",

        "- Give specific examples rather than general claims.",

        "- Explain your own contribution and the outcome.",

        "- Keep each answer focused on the question.",

        "",

        "### Suggested next steps",

        "1. Practise answering each question aloud.",

        "2. Add one concrete example to answers about skills or strengths.",

        "3. Explain the result or what you learned.",

        "",

        "**Practice-only assessment:** This demo report uses simple "
        "writing checks. It is not an AI evaluation or professional assessment."

    ]

    return "\n".join(lines)


# --------------------------------------------------
# INTERVIEW SETUP
# --------------------------------------------------

st.header("1. Set Up Your Interview")

role = st.text_input(
    "Target Job Role",
    placeholder="Example: Software Engineer",
)

experience = st.selectbox(
    "Experience Level",
    [
        "Student / Fresher",
        "0-2 years",
        "3-5 years",
        "6-10 years",
        "10+ years"
    ],
)

difficulty = st.selectbox(
    "Interview Difficulty",
    ["Easy", "Medium", "Advanced"],
)

resume = st.file_uploader(
    "Upload Your Resume (PDF)",
    type=["pdf"],
)


# --------------------------------------------------
# START INTERVIEW AND SAVE TO SUPABASE
# --------------------------------------------------

if st.button("🚀 Start My Interview", type="primary"):

    if not role.strip():

        st.warning("Please enter your target job role.")

    elif resume is None:

        st.warning("Please upload your resume.")

    else:

        try:

            pdf = PdfReader(
                io.BytesIO(resume.getvalue())
            )

            resume_text = ""

            for page in pdf.pages:

                resume_text += (
                    page.extract_text() or ""
                ) + "\n"

            if not resume_text.strip():

                st.error(
                    "Unable to extract text from this PDF. "
                    "Please try a text-based PDF."
                )

                st.stop()

            user_id = get_user_id()

            if not user_id:

                st.error(
                    "User session not found. Please log in again."
                )

                st.stop()

            # Create permanent interview record
            interview_data = {

                "user_id": user_id,

                "role": role.strip(),

                "experience": experience,

                "difficulty": difficulty,

                "resume_name": resume.name,

                "status": "in_progress"

            }

            result = (
                supabase
                .table("interviews")
                .insert(interview_data)
                .select("id")
                .execute()
            )

            if not result.data:

                st.error("Could not save your interview.")

                st.stop()

            # Save generated interview UUID
            st.session_state.interview_id = (
                result.data[0]["id"]
            )

            # Save interview information in Streamlit
            st.session_state.resume_text = resume_text[:12000]

            st.session_state.resume_name = resume.name

            st.session_state.role = role.strip()

            st.session_state.experience = experience

            st.session_state.difficulty = difficulty

            st.session_state.messages = []

            st.session_state.answers = []

            st.session_state.question_number = 1

            st.session_state.report = None

            # Generate first question
            first_question = make_question(
                role,
                1,
                resume_text
            )

            st.session_state.current_question = first_question

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": first_question
                }
            )

            st.session_state.started = True

            st.success(
                "Interview successfully saved!"
            )

            st.rerun()

        except Exception as error:

            st.error(
                f"Could not start the interview: {error}"
            )


# --------------------------------------------------
# INTERVIEW ROOM
# --------------------------------------------------

if st.session_state.started:

    st.divider()

    st.header("2. Your Interview Practice Room")

    st.write(
        "**Job Role:**",
        st.session_state.role
    )

    st.write(
        "**Experience:**",
        st.session_state.experience
    )

    st.write(
        "**Difficulty:**",
        st.session_state.difficulty
    )

    st.caption(
        f"Resume uploaded: {st.session_state.resume_name}"
    )

    st.caption(
        "Your interview and answers are saved in Supabase. "
        "The PDF itself and extracted resume text are not "
        "currently stored permanently."
    )

    # Display conversation
    for message in st.session_state.messages:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

    # Display answer box when the latest message is a question
    if (
        st.session_state.messages
        and st.session_state.messages[-1]["role"] == "assistant"
    ):

        st.subheader("Your answer")

        answer = st.text_area(
            "Type your answer below",
            key=f"answer_{st.session_state.question_number}",
            height=150,
            placeholder=(
                "Write your answer as you would say it in an interview..."
            ),
        )

        if st.button(
            "Submit My Answer",
            type="primary"
        ):

            if not answer.strip():

                st.warning(
                    "Please type an answer before submitting."
                )

            else:

                try:

                    user_id = get_user_id()

                    interview_id = st.session_state.interview_id

                    current_question = (
                        st.session_state.current_question
                    )

                    if not interview_id or not user_id:

                        st.error(
                            "Your interview session is missing. "
                            "Please start a new interview."
                        )

                        st.stop()

                    # Evaluate answer
                    strengths, improvements, word_count = (
                        evaluate_answer(answer)
                    )

                    # Prepare evaluation
                    evaluation = {

                        "word_count": word_count,

                        "strengths": strengths,

                        "improvements": improvements

                    }

                    # Save answer permanently in Supabase
                    answer_data = {

                        "interview_id": interview_id,

                        "user_id": user_id,

                        "question": current_question,

                        "answer": answer.strip(),

                        "evaluation": evaluation

                    }

                    (
                        supabase
                        .table("interview_answers")
                        .insert(answer_data)
                        .execute()
                    )

                    # Create feedback
                    feedback = "### Practice feedback\n\n"

                    feedback += "**What you did well**\n"

                    feedback += "\n".join(
                        f"- {item}" for item in strengths
                    )

                    feedback += "\n\n**What to improve**\n"

                    feedback += "\n".join(
                        f"- {item}" for item in improvements
                    )

                    feedback += (
                        "\n\n*This feedback uses basic text checks "
                        "and is not generated by an AI model.*"
                    )

                    # Update local conversation
                    st.session_state.messages.append(
                        {
                            "role": "user",
                            "content": answer.strip()
                        }
                    )

                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": feedback
                        }
                    )

                    # Store answer in session
                    st.session_state.answers.append(
                        {

                            "question": current_question,

                            "answer": answer.strip(),

                            "word_count": word_count,

                            "strengths": strengths,

                            "improvements": improvements

                        }
                    )

                    # Generate next question
                    st.session_state.question_number += 1

                    next_question = make_question(
                        st.session_state.role,
                        st.session_state.question_number,
                        st.session_state.resume_text
                    )

                    st.session_state.current_question = next_question

                    st.session_state.messages.append(
                        {
                            "role": "assistant",
                            "content": next_question
                        }
                    )

                    st.success("Your answer has been saved!")

                    st.rerun()

                except Exception as error:

                    st.error(
                        f"Could not save your answer: {error}"
                    )


    # --------------------------------------------------
    # PRACTICE REPORT
    # --------------------------------------------------

    st.divider()

    st.header("3. Your Practice Report")

    if st.button("📊 Generate Practice Report"):

        if not st.session_state.answers:

            st.warning(
                "Please submit at least one answer first."
            )

        else:

            try:

                report_text = build_report(
                    st.session_state.answers,
                    st.session_state.role
                )

                user_id = get_user_id()

                interview_id = st.session_state.interview_id

                # Store report as JSON in Supabase
                report_data = {

                    "markdown": report_text,

                    "answers_count": len(
                        st.session_state.answers
                    ),

                    "average_answer_words": round(
                        sum(
                            item["word_count"]
                            for item in st.session_state.answers
                        )
                        / len(st.session_state.answers)
                    )

                }

                (
                    supabase
                    .table("interviews")
                    .update(
                        {
                            "report": report_data,
                            "status": "completed"
                        }
                    )
                    .eq("id", interview_id)
                    .eq("user_id", user_id)
                    .execute()
                )

                st.session_state.report = report_text

                st.success(
                    "Your practice report has been saved!"
                )

                st.rerun()

            except Exception as error:

                st.error(
                    f"Could not save your report: {error}"
                )

    if st.session_state.report:

        st.markdown(
            st.session_state.report
        )


    # --------------------------------------------------
    # START NEW INTERVIEW
    # --------------------------------------------------

    if st.button("🔄 Start New Interview"):

        for key, value in defaults.items():

            st.session_state[key] = value

        st.rerun()


# --------------------------------------------------
# PREVIOUS INTERVIEWS
# --------------------------------------------------

st.divider()

st.header("4. Your Previous Interviews")

if st.button("📚 Load My Interview History"):

    try:

        user_id = get_user_id()

        history = (
            supabase
            .table("interviews")
            .select(
                "id, role, experience, difficulty, "
                "status, overall_score, report, created_at"
            )
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .limit(20)
            .execute()
        )

        st.session_state.interview_history = history.data or []

    except Exception as error:

        st.error(
            f"Could not load interview history: {error}"
        )

if "interview_history" in st.session_state:

    history = st.session_state.interview_history

    if not history:

        st.info("You don't have any previous interviews yet.")

    else:

        for index, item in enumerate(history, start=1):

            with st.expander(
                f"{index}. {item.get('role') or 'Untitled Interview'}"
            ):

                st.write(
                    "**Experience:**",
                    item.get("experience") or "Not specified"
                )

                st.write(
                    "**Difficulty:**",
                    item.get("difficulty") or "Not specified"
                )

                st.write(
                    "**Status:**",
                    item.get("status") or "Not specified"
                )

                st.write(
                    "**Date:**",
                    item.get("created_at") or "Not available"
                )

                if item.get("overall_score") is not None:

                    st.write(
                        "**Score:**",
                        item["overall_score"]
                    )

                saved_report = item.get("report")

                if isinstance(saved_report, dict):

                    report_markdown = saved_report.get("markdown")

                    if report_markdown:

                        st.markdown(report_markdown)

                    else:

                        st.write(
                            "A saved report is available, "
                            "but its format is not recognised."
                        )

                elif saved_report:

                    st.json(saved_report)

                else:

                    st.caption(
                        "No practice report has been generated yet."
                    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "InterviewMate AI | Practise. Improve. Succeed."
)
