import { useState } from "react";
import { useChatStore } from "../../stores/chatStore";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

export function ChatInput() {
  const [text, setText] = useState("");
  const send = useChatStore((s) => s.send);
  const cancel = useChatStore((s) => s.cancel);
  const isStreaming = useChatStore((s) => s.isStreaming);
  const sessionId = useChatStore((s) => s.sessionId);

  const onSend = async () => {
    if (!text.trim() || isStreaming || !sessionId) return;
    const t = text.trim();
    setText("");
    await send(t);
  };

  return (
    <div className="border-t p-3">
      <div className="mx-auto max-w-5xl flex gap-2">
      <Textarea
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
        className="flex-1 resize-none"
        disabled={isStreaming || !sessionId}
      />
      {isStreaming ? (
        <Button variant="destructive" onClick={cancel}>
          停止
        </Button>
      ) : (
        <Button onClick={onSend} disabled={!text.trim() || !sessionId}>
          发送
        </Button>
      )}
      </div>
    </div>
  );
}
