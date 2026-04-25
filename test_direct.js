const axios = require('axios');
require('dotenv').config();

async function testDirect() {
  const url = `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${process.env.GEMINI_API_KEY}`;
  
  try {
    const response = await axios.post(url, {
      contents: [{ parts: [{ text: "Hi" }] }]
    });
    console.log('Success:', JSON.stringify(response.data, null, 2));
  } catch (err) {
    if (err.response) {
      console.log('Error:', err.response.status, err.response.data);
    } else {
      console.log('Error:', err.message);
    }
  }
}

testDirect();
