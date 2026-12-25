export const EMOTIONS = ["neutral", "calm", "happy", "sad", "angry", "fearful", "disgust", "surprised"];

export const EMOTION_COLORS = {
  neutral: "#94a3b8",
  calm: "#38bdf8",
  happy: "#facc15",
  sad: "#6366f1",
  angry: "#ef4444",
  fearful: "#c084fc",
  disgust: "#22c55e",
  surprised: "#fb923c",
};

export const cap = (s) => (s ? s[0].toUpperCase() + s.slice(1) : "");
export const pct = (x, d = 1) => (x == null ? "-" : `${(x * 100).toFixed(d)}%`);

export function formatDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}
