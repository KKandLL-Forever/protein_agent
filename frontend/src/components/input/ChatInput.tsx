import { useState } from "react";
import { useChatStore } from "../../stores/chatStore";

export function ChatInput() {
  const [text, setText] = useState("");
  const send = useChatStore((s) => s.send);
  const isStreaming = useChatStore((s) => s.isStreaming);
  const sessionId = useChatStore((s) => s.sessionId);

  const onSend = async () => {
    if (!text.trim() || isStreaming || !sessionId) return;
    const t = text.trim();
    setText("");
    await send(t);
  };

  return (
    <div className="border-t p-3 flex gap-2">
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            void onSend();
          }
        }}
        placeholder="试试: 预测序列 MKLVTV 的性质,或查询 UniProt P12345"
        rows={2}
        className="flex-1 border rounded px-3 py-2 resize-none"
        disabled={isStreaming || !sessionId}
      />
      <button
        onClick={onSend}
        disabled={isStreaming || !text.trim() || !sessionId}
        className="px-4 py-2 bg-blue-600 text-white rounded disabled:bg-gray-300"
      >
        {isStreaming ? "进行中..." : "发送"}
      </button>
    </div>
  );
}
