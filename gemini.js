const { GoogleGenerativeAI } = require("@google/generative-ai");
const axios = require('axios');
require('dotenv').config();

// API Keyni tekshiramiz
if (!process.env.GEMINI_API_KEY) {
    console.error("XATOLIK: GEMINI_API_KEY topilmadi!");
}

const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);

async function getChatResponse(message) {
  try {
    // Eng barqaror model nomidan foydalanamiz
    const model = genAI.getGenerativeModel({ model: "gemini-2.5-flash-lite" });
    const result = await model.generateContent(message);
    const response = await result.response;
    return response.text();
  } catch (error) {
    console.error('Gemini Chat Error:', error.message);
    if (error.message.includes('not found') || error.message.includes('404')) {
        return "Xatolik: Model topilmadi. API Key sozlamalarini yoki model yoqilganligini tekshiring.";
    }
    return "Kechirasiz, javob berishda xatolik yuz berdi: " + error.message;
  }
}

async function getVisionResponse(imageUrl, userPrompt = "Ushbu rasmni tahlil qiling.") {
    const models = ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-2.5-flash-lite"];
    
    for (const modelName of models) {
        try {
            console.log(`Vision so'ralmoqda (Model: ${modelName}):`, imageUrl);
            const model = genAI.getGenerativeModel({ 
                model: modelName,
                systemInstruction: "Siz qisqa javob beruvchi assistentsiz. Faqat berilgan savolga javob bering, ortiqcha gapirmang va savol bermang."
            });
            
            const response = await axios.get(imageUrl, { responseType: 'arraybuffer' });
            const base64Data = Buffer.from(response.data, 'binary').toString('base64');
            
            const result = await model.generateContent([
                userPrompt,
                {
                    inlineData: {
                        data: base64Data,
                        mimeType: "image/jpeg"
                    }
                }
            ]);
            const res = await result.response;
            return res.text();
        } catch (error) {
            console.error(`${modelName} Vision Error:`, error.message);
            if (modelName === models[models.length - 1]) {
                throw error;
            }
            // Continue to next model if 429 or other error
        }
    }
}

module.exports = { getChatResponse, getVisionResponse };
