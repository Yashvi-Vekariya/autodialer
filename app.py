import streamlit as st
from twilio.rest import Client
from datetime import datetime
import os
from dotenv import load_dotenv
import time
import re
import google.generativeai as genai

# MUST BE FIRST STREAMLIT COMMAND
st.set_page_config(page_title="AutoDialer", page_icon="📞", layout="wide")

# Load environment variables
load_dotenv()

# Twilio credentials
TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN')
TWILIO_PHONE_NUMBER = os.getenv('TWILIO_PHONE_NUMBER')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')

# Initialize session state
if 'call_logs' not in st.session_state:
    st.session_state.call_logs = []
if 'phone_numbers' not in st.session_state:
    st.session_state.phone_numbers = []
if 'message_to_say' not in st.session_state:
    st.session_state.message_to_say = "Hello, this is a test call from AutoDialer."
if 'generated_blog' not in st.session_state:
    st.session_state.generated_blog = None

def check_twilio_connection():
    """Check Twilio connection and return status"""
    if not all([TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER]):
        return False, "Twilio credentials are missing. Please check your .env file.", None
    
    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        test_account = client.api.accounts(TWILIO_ACCOUNT_SID).fetch()
        return True, "Successfully connected to Twilio", client
    except Exception as e:
        return False, f"Failed to connect to Twilio: {str(e)}", None

def format_phone_number(number):
    """Format phone number to E.164 standard"""
    # Remove all non-digit characters except +
    cleaned = re.sub(r'[^\d+]', '', number.strip())
    
    # If already has +, return as is
    if cleaned.startswith('+'):
        return cleaned
    
    # If starts with 91 (India code), add +
    if cleaned.startswith('91') and len(cleaned) >= 12:
        return f'+{cleaned}'
    
    # If it's a 10-digit Indian number, add +91
    if len(cleaned) == 10:
        return f'+91{cleaned}'
    
    # Otherwise, add + if not present
    return f'+{cleaned}' if not cleaned.startswith('+') else cleaned

def make_call(client, to_number, message, from_number):
    """Make a call using Twilio"""
    if not client:
        return {
            'status': 'failed',
            'error': 'Twilio not properly configured',
            'to': to_number,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'duration': 0
        }
    
    try:
        # Format the phone number
        formatted_number = format_phone_number(to_number)
        
        # Create TwiML with better voice settings
        twiml = f'''<Response>
            <Say voice="Polly.Joanna" language="en-IN">{message}</Say>
        </Response>'''
        
        # Make the call
        call = client.calls.create(
            twiml=twiml,
            to=formatted_number,
            from_=from_number,
            status_callback_method='POST',
            status_callback_event=['initiated', 'ringing', 'answered', 'completed']
        )
        
        # Wait a moment and check status
        time.sleep(2)
        call = client.calls(call.sid).fetch()
        
        return {
            'status': 'success' if call.status != 'failed' else 'failed',
            'call_sid': call.sid,
            'to': formatted_number,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'call_status': call.status,
            'duration': call.duration or 0
        }
    except Exception as e:
        return {
            'status': 'failed',
            'error': str(e),
            'to': to_number,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            'duration': 0
        }

def generate_blog(topic):
    """Generate a blog post using Gemini API"""
    if not GEMINI_API_KEY:
        return "Error: Gemini API key not found. Please add GEMINI_API_KEY to your .env file."
    
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel('gemini-2.5-flash')
        
        prompt = f"""Write a detailed and engaging blog post about: {topic}
        
        The blog should be well-structured with:
        - An attention-grabbing introduction
        - Clear sections with headings
        - Informative and engaging content
        - A conclusion that summarizes key points
        
        Make it sound professional yet conversational."""
        
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"Error generating blog: {str(e)}"
    """Parse AI command to extract phone number and message"""
    # Extract phone number patterns
    phone_patterns = [
        r'\+91\d{10}',  # +91XXXXXXXXXX
        r'91\d{10}',     # 91XXXXXXXXXX
        r'\d{10}',       # XXXXXXXXXX
        r'1800\d{6,7}',  # 1800 numbers
        r'\+1\d{10}',    # US numbers
    ]
    
    phone_number = None
    for pattern in phone_patterns:
        match = re.search(pattern, command)
        if match:
            phone_number = match.group(0)
            break
    
    # Extract message after "say" or "tell"
    message_match = re.search(r'(?:say|tell)\s+["\']?(.+?)["\']?(?:\.|$)', command, re.IGNORECASE)
    message = message_match.group(1) if message_match else "Hello, this is a test call from AutoDialer."
    
    return phone_number, message

def main():
    st.title("📞 AutoDialer")
    
    # Check Twilio connection
    twilio_connected, connection_message, client = check_twilio_connection()
    
    if twilio_connected:
        st.success(f"✅ {connection_message}")
    else:
        st.error(f"⚠️ {connection_message}")
        if "missing" in connection_message:
            st.code("""TWILIO_ACCOUNT_SID=your_account_sid_here
TWILIO_AUTH_TOKEN=your_auth_token_here
TWILIO_PHONE_NUMBER=+1234567890  # Your Twilio number in E.164 format""")
        st.stop()
    
    st.markdown("---")
    
    # Sidebar for AI Prompt
    # Blog Generation Section
    st.sidebar.header("✍️ Blog Generator")
    blog_topic = st.sidebar.text_input("Enter a topic for your blog post:")
    
    if st.sidebar.button("Generate Blog"):
        if blog_topic.strip():
            with st.spinner('Generating blog post...'):
                st.session_state.generated_blog = generate_blog(blog_topic)
        else:
            st.sidebar.warning("Please enter a topic for the blog post.")
    
    # Display generated blog in the sidebar if it exists
    if st.session_state.generated_blog:
        st.sidebar.markdown("---")
        st.sidebar.subheader("Generated Blog")
        st.sidebar.markdown(st.session_state.generated_blog)
    
    st.sidebar.markdown("---")
    st.sidebar.header("🤖 AI Voice Assistant")
    st.sidebar.markdown("*Natural language commands for calling*")
    
    ai_prompt = st.sidebar.text_area(
        "Enter your command:", 
        "Make a call to xxxxxxx and say 'Hello, this is a test call.'",
        height=100
    )
    
    if st.sidebar.button("🚀 Execute Command", type="primary"):
        phone_number, message = parse_ai_command(ai_prompt)
        
        if phone_number:
            st.sidebar.info(f"📱 Number: {phone_number}\n💬 Message: {message}")
            
            with st.spinner(f"Calling {phone_number}..."):
                result = make_call(client, phone_number, message, TWILIO_PHONE_NUMBER)
                st.session_state.call_logs.append(result)
                
                if result['status'] == 'success':
                    st.sidebar.success(f"✅ Call initiated to {phone_number}")
                else:
                    st.sidebar.error(f"❌ Failed: {result.get('error', 'Unknown error')}")
        else:
            st.sidebar.error("❌ Could not find a valid phone number in your command.")
    
    # Main content - Tabs
    tab1, tab2, tab3 = st.tabs(["📋 Bulk Dialing", "📊 Call Logs", "ℹ️ Instructions"])
    
    with tab1:
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.header("Upload Phone Numbers")
            
            # File uploader
            uploaded_file = st.file_uploader("Upload CSV file with phone numbers", type=['csv'])
            
            if uploaded_file is not None:
                try:
                    content = uploaded_file.getvalue().decode("utf-8").strip()
                    lines = content.split('\n')
                    
                    # Parse phone numbers (skip header if present)
                    phone_numbers = []
                    for line in lines:
                        line = line.strip()
                        if line and not line.lower().startswith('phone'):
                            phone_numbers.append(line)
                    
                    st.session_state.phone_numbers = phone_numbers
                    
                    st.success(f"✅ Loaded {len(phone_numbers)} phone numbers")
                    st.write("**Preview (first 5 numbers):**")
                    for num in phone_numbers[:5]:
                        st.code(num)
                    
                except Exception as e:
                    st.error(f"Error reading file: {str(e)}")
            
            # Manual input
            st.markdown("---")
            st.subheader("Or paste phone numbers")
            manual_input = st.text_area(
                "Enter phone numbers (one per line)",
                height=150,
                placeholder="xxxxxx\nxxxxxx\n1800123456"
            )
            
            if st.button("Load Manual Numbers"):
                if manual_input:
                    phone_numbers = [line.strip() for line in manual_input.split('\n') if line.strip()]
                    st.session_state.phone_numbers = phone_numbers
                    st.success(f"✅ Loaded {len(phone_numbers)} phone numbers")
        
        with col2:
            st.header("Call Settings")
            
            # Message input
            st.session_state.message_to_say = st.text_area(
                "Message to speak:",
                value=st.session_state.message_to_say,
                height=150
            )
            
            st.info("💡 Tip: Use toll-free numbers (1800-xxx-xxxx) for testing!")
        
        # Start calling
        if st.session_state.phone_numbers:
            st.markdown("---")
            st.subheader(f"Ready to call {len(st.session_state.phone_numbers)} numbers")
            
            col1, col2, col3 = st.columns([1, 1, 2])
            with col1:
                max_calls = st.number_input("Max calls to make:", min_value=1, max_value=100, value=min(10, len(st.session_state.phone_numbers)))
            with col2:
                delay_seconds = st.number_input("Delay between calls (sec):", min_value=1, max_value=60, value=3)
            
            if st.button("📞 START AUTO-DIALING", type="primary", use_container_width=True):
                progress_bar = st.progress(0)
                status_container = st.empty()
                
                numbers_to_call = st.session_state.phone_numbers[:max_calls]
                total_calls = len(numbers_to_call)
                
                for i, number in enumerate(numbers_to_call):
                    status_container.info(f"📞 Calling {i+1}/{total_calls}: {number}")
                    
                    result = make_call(client, number, st.session_state.message_to_say, TWILIO_PHONE_NUMBER)
                    st.session_state.call_logs.append(result)
                    
                    progress = (i + 1) / total_calls
                    progress_bar.progress(progress)
                    
                    if result['status'] == 'success':
                        status_container.success(f"✅ Call {i+1}/{total_calls} - {number} - Status: {result.get('call_status', 'initiated')}")
                    else:
                        status_container.error(f"❌ Call {i+1}/{total_calls} - {number} - Error: {result.get('error', 'Unknown')}")
                    
                    if i < total_calls - 1:
                        time.sleep(delay_seconds)
                
                st.success(f"🎉 All {total_calls} calls completed!")
    
    with tab2:
        st.header("Call Logs & Statistics")
        
        if st.session_state.call_logs:
            # Statistics
            col1, col2, col3, col4 = st.columns(4)
            
            total = len(st.session_state.call_logs)
            successful = sum(1 for log in st.session_state.call_logs if log['status'] == 'success')
            failed = total - successful
            
            with col1:
                st.metric("📊 Total Calls", total)
            with col2:
                st.metric("✅ Successful", successful)
            with col3:
                st.metric("❌ Failed", failed)
            with col4:
                success_rate = (successful / total * 100) if total > 0 else 0
                st.metric("📈 Success Rate", f"{success_rate:.1f}%")
            
            st.markdown("---")
            
            # Detailed logs
            st.subheader("Detailed Call Logs")
            
            for idx, log in enumerate(reversed(st.session_state.call_logs), 1):
                with st.expander(f"Call {len(st.session_state.call_logs) - idx + 1}: {log['to']} - {log['timestamp']}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write("**Status:**", "✅ Success" if log['status'] == 'success' else "❌ Failed")
                        st.write("**Phone:**", log['to'])
                        st.write("**Time:**", log['timestamp'])
                    with col2:
                        if log['status'] == 'success':
                            st.write("**Call SID:**", log.get('call_sid', 'N/A'))
                            st.write("**Call Status:**", log.get('call_status', 'N/A'))
                            st.write("**Duration:**", f"{log.get('duration', 0)}s")
                        else:
                            st.write("**Error:**", log.get('error', 'Unknown error'))
            
            if st.button("🗑️ Clear All Logs"):
                st.session_state.call_logs = []
                st.rerun()
        else:
            st.info("No call logs yet. Make some calls to see them here!")
    
    with tab3:
        st.header("📖 Instructions")
        
        st.markdown("""
        ### Setup Steps:
        
        1. **Get Twilio Account:**
           - Sign up at [twilio.com](https://www.twilio.com/try-twilio)
           - Get your Account SID, Auth Token, and a phone number
        
        2. **Configure .env file:**
           ```
           TWILIO_ACCOUNT_SID=your_account_sid
           TWILIO_AUTH_TOKEN=your_auth_token
           TWILIO_PHONE_NUMBER=+1234567890
           ```
        
        3. **Install dependencies:**
           ```bash
           pip install streamlit twilio python-dotenv
           ```
        
        4. **Run the app:**
           ```bash
           streamlit run app.py
           ```
        
        ### Features:
        - 🤖 AI-powered natural language commands
        - 📁 CSV file upload for bulk calling
        - 📝 Manual phone number input
        - 📊 Real-time call statistics
        - 📞 Configurable voice messages
        - ⏱️ Adjustable delays between calls
        
        ### Testing Tips:
        - ⚠️ **Use toll-free numbers (1800-xxx-xxxx) for testing**
        - Don't call real people without permission
        - Respect local regulations and calling hours
        - Twilio trial accounts have limitations
        
        ### AI Command Examples:
        - "Make a call to xxxxxxxx and say 'This is a test'"
        - "Call 1800123456 and tell 'Hello from AutoDialer'"
        - "Dial +919876543210 say 'Important notification'"
        
        ### Common Issues:
        - **Authentication Error**: Check your Twilio credentials in .env file
        - **Invalid Phone Number**: Ensure numbers are in E.164 format (+countrycode + number)
        - **Trial Account Limitations**: Can only call verified numbers
        - **Rate Limits**: Add delays between calls (3-5 seconds recommended)
        """)

if __name__ == "__main__":
    main()