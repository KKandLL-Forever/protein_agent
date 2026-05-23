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
          <div className={cn(
            "prose prose-sm max-w-none break-words",
            // tighten chat density
            "prose-p:my-1.5 prose-headings:my-2 prose-ul:my-2 prose-ol:my-2 prose-li:my-0",
            "prose-pre:my-2 prose-pre:bg-slate-900 prose-pre:text-slate-100 prose-pre:rounded-md prose-pre:px-3 prose-pre:py-2",
            "prose-code:before:content-none prose-code:after:content-none prose-code:rounded prose-code:px-1 prose-code:py-0.5",
            // colors per bubble
            isUser
              ? "prose-invert prose-code:bg-blue-700/60 prose-a:text-blue-100"
              : "prose-code:bg-slate-200 prose-a:text-blue-700",
          )}>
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
