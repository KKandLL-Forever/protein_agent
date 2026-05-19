import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { ChatMessage } from "../../types/events";
import { ToolCallCard } from "./ToolCallCard";
import { ToolResultCard } from "./ToolResultCard";
import { cn } from "../../lib/utils";

export function MessageBubble({ message }: { message: ChatMessage }) {
  if (message.role === "tool") {
    return message.toolResult ? <ToolResultCard result={message.toolResult} /> : null;
  }
  const isUser = message.role === "user";
  return (
    <div className={cn("my-3 flex", isUser ? "justify-end" : "justify-start")}>
      <div className={cn(
        "max-w-2xl rounded-lg px-3 py-2",
        isUser ? "bg-blue-600 text-white" : "bg-gray-100 text-gray-900",
      )}>
        {message.content && (
          <div className="prose prose-sm max-w-none">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
          </div>
        )}
        {message.toolCalls?.map((tc) => (
          <ToolCallCard key={tc.id} name={tc.name} args={tc.args} />
        ))}
      </div>
    </div>
  );
}
