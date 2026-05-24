import { useEffect, useRef, useState } from "react";
import { ArrowDown } from "lucide-react";
import { useChatStore } from "../../stores/chatStore";
import { MessageBubble } from "./MessageBubble";
import { Button } from "@/components/ui/button";

const STICK_THRESHOLD_PX = 80;

export function MessageList() {
  const messages = useChatStore((s) => s.messages);
  const containerRef = useRef<HTMLDivElement>(null);
  const endRef = useRef<HTMLDivElement>(null);
  // Whether to keep pinning to bottom on new content. True if user is near the bottom.
  const stickToBottomRef = useRef(true);
  const [showJumpButton, setShowJumpButton] = useState(false);

  // Track user's scroll position to decide whether we should auto-stick.
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const onScroll = () => {
      const distanceFromBottom = el.scrollHeight - el.scrollTop - el.clientHeight;
      const nearBottom = distanceFromBottom < STICK_THRESHOLD_PX;
      stickToBottomRef.current = nearBottom;
      setShowJumpButton(!nearBottom);
    };
    el.addEventListener("scroll", onScroll, { passive: true });
    return () => el.removeEventListener("scroll", onScroll);
  }, []);

  // Auto-scroll only when we're still stuck to bottom.
  useEffect(() => {
    if (stickToBottomRef.current) {
      endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
    }
  }, [messages]);

  const jumpToBottom = () => {
    stickToBottomRef.current = true;
    setShowJumpButton(false);
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  };

  return (
    <div className="relative flex-1 overflow-hidden">
      <div ref={containerRef} className="absolute inset-0 overflow-y-auto">
        <div className="mx-auto max-w-5xl px-4">
          {messages.map((m) => (
            <MessageBubble key={m.id} message={m} />
          ))}
          <div ref={endRef} />
        </div>
      </div>
      {showJumpButton && (
        <Button
          size="sm"
          variant="secondary"
          onClick={jumpToBottom}
          className="absolute bottom-3 left-1/2 -translate-x-1/2 shadow-md gap-1.5"
        >
          <ArrowDown className="h-3.5 w-3.5" />
          回到底部
        </Button>
      )}
    </div>
  );
}
