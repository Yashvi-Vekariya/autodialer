# AutoDialer with Streamlit

A simple autodialer application that allows you to make automated phone calls using Twilio's API with a Streamlit interface.

## Features

- Upload a list of phone numbers via CSV or Excel
- AI-powered voice assistant that responds to natural language commands
- Make automated calls with custom messages
- View call logs and statistics
- Simple and intuitive interface

## Prerequisites

- Python 3.7+
- Twilio account (https://www.twilio.com/)
- A Twilio phone number with voice capabilities

## Setup

1. Clone this repository
2. Install the required packages:
   ```
   pip install -r requirements.txt
   ```
3. Create a `.env` file in the project root with your Twilio credentials:
   ```
   TWILIO_ACCOUNT_SID=your_account_sid_here
   TWILIO_AUTH_TOKEN=your_auth_token_here
   TWILIO_PHONE_NUMBER=your_twilio_phone_number
   ```
4. Run the application:
   ```
   streamlit run app.py
   ```

## Usage

1. **Upload Phone Numbers**:
   - Prepare a CSV or Excel file with a column of phone numbers
   - Click "Browse files" to upload your file
   - The app will show a preview of the data

2. **Make Calls**:
   - Enter a message to be read during the call
   - Click "Start Auto-Dialing" to begin making calls
   - View real-time call logs and statistics

3. **AI Voice Assistant**:
   - Use the sidebar to enter natural language commands
   - Example: "Make a call to 1800-123-4567 and say 'Hello, this is a test call'"
   - Click "Execute Command" to run the command

## Testing

For testing, use test numbers provided by Twilio (e.g., +15005550006) to avoid making real calls.

## License

This project is open source and available under the MIT License.
