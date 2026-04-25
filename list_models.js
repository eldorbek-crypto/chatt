const axios = require('axios');
require('dotenv').config();

async function listModels() {
    const apiKey = process.env.GEMINI_API_KEY;
    const url = `https://generativelanguage.googleapis.com/v1/models?key=${apiKey}`;
    
    try {
        const response = await axios.get(url);
        console.log('Available Models:', response.data.models.map(m => m.name));
    } catch (e) {
        console.error('List Error:', e.response ? e.response.data : e.message);
    }
}

listModels();
