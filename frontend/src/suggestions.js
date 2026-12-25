// Simple wellbeing suggestions shown after a prediction (general tips, not medical advice).
export const SUGGESTIONS = {
  neutral: {
    message: "You sound calm and balanced.",
    tips: ["Use this steady mood for focused work or planning.", "Take a short stretch or water break.", "Do something you enjoy to add a little positivity."],
  },
  calm: {
    message: "You sound relaxed and peaceful.",
    tips: ["Keep it up with a few minutes of deep breathing.", "Write down what is helping you feel calm.", "Spend quiet time with music or a book."],
  },
  happy: {
    message: "You sound happy. That's great!",
    tips: ["Share the good mood with a friend or family member.", "Note what made you happy so you can repeat it.", "Use the energy for something creative or active."],
  },
  sad: {
    message: "You sound a bit down.",
    tips: ["Go for a short walk outside, even 10 minutes helps.", "Try 5 minutes of meditation or slow breathing.", "Listen to music you like, or talk to a friend.", "If sadness lasts for weeks, please talk to someone you trust or a counselor."],
  },
  angry: {
    message: "You sound frustrated or angry.",
    tips: ["Pause and take 10 slow, deep breaths.", "Step away from the situation for a few minutes.", "Drink some water or take a brisk walk.", "Write down what is bothering you before reacting."],
  },
  fearful: {
    message: "You sound anxious or afraid.",
    tips: ["Try the 5-4-3-2-1 grounding exercise: name 5 things you see, 4 you feel, 3 you hear, 2 you smell, 1 you taste.", "Breathe in for 4 seconds, hold for 4, out for 6.", "Talk to someone you trust about what worries you.", "If anxiety is frequent, consider speaking with a professional."],
  },
  disgust: {
    message: "You sound uncomfortable or put off.",
    tips: ["Move away from whatever is bothering you, if you can.", "Take a few deep breaths and get some fresh air.", "Do something pleasant to reset your mood.", "Talk about what upset you instead of keeping it inside."],
  },
  surprised: {
    message: "You sound surprised.",
    tips: ["Take a moment to breathe and process what happened.", "If it was good news, enjoy it and share it.", "If it was unexpected stress, write down your next steps one by one."],
  },
};
