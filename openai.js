const { OpenAI } = require('openai');
require('dotenv').config();

const openai = new OpenAI({
  apiKey: process.env.OPENAI_API_KEY,
});

async function getChatResponse(message, history = []) {
  try {
    const response = await openai.chat.completions.create({
      model: "gpt-4o",
      messages: [
        { role: "system", content: "You are a professional and helpful AI assistant. Answer questions accurately and concisely. In Uzbek language if the user speaks Uzbek." },
        ...history,
        { role: "user", content: message }
      ],
    });
    return response.choices[0].message.content;
  } catch (error) {
    console.error('OpenAI Text Error:', error);
    return "Kechirasiz, javob berishda xatolik yuz berdi.";
  }
}

async function getVisionResponse(imageUrl, prompt = "Ushbu rasmdagi savollarga yoki topshiriqlarga yechim topib bering.") {
  try {
    const response = await openai.chat.completions.create({
      model: "gpt-4o",
      messages: [
        {
          role: "user",
          content: [
            { type: "text", text: prompt },
            {
              type: "image_url",
              image_url: {
                "url": imageUrl,
              },
            },
          ],
        },
      ],
    });
    return response.choices[0].message.content;
  } catch (error) {
    console.error('OpenAI Vision Error:', error);
    return "Rasmni tahlil qilishda xatolik yuz berdi.";
  }
}

module.exports = { getChatResponse, getVisionResponse };
