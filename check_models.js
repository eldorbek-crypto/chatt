const { GoogleGenerativeAI } = require("@google/generative-ai");
require('dotenv').config();

const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY);

async function checkModels() {
  try {
    // Eng ko'p ishlatiladigan model nomlarini sinab ko'ramiz
    const modelsToTry = ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-2.0-flash-lite"];
    
    for (const modelName of modelsToTry) {
      console.log(`Checking ${modelName}...`);
      try {
        const model = genAI.getGenerativeModel({ model: modelName });
        const result = await model.generateContent("Salom");
        console.log(`✅ ${modelName} ishladi:`, result.response.text());
        return modelName; // Ishlagan birinchi modelni qaytaramiz
      } catch (err) {
        console.log(`❌ ${modelName} ishlamadi: ${err.message}`);
      }
    }
  } catch (e) {
    console.error('Umumiy xatolik:', e.message);
  }
}

checkModels();
