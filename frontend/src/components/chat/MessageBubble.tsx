import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { ChatMessage } from "../../types/events";
import { PlanCard } from "./PlanCard";
import { ToolCallCard } from "./ToolCallCard";
import { ToolResultCard } from "./ToolResultCard";
import { cn } from "../../lib/utils";
import { useChatStore } from "../../stores/chatStore";

export function MessageBubble({ message }: { message: ChatMessage }) {
  const messages = useChatStore((s) => s.messages);
  const isStreaming = useChatStore((s) => s.isStreaming);

  if (message.role === "tool") {
    return message.toolResult ? <ToolResultCard result={message.toolResult} /> : null;
  }
  const isUser = message.role === "user";

  const completedToolCallIds = new Set(
    messages.filter((m) => m.role === "tool" && m.toolCallId).map((m) => m.toolCallId!),
  );
  const isLastMessage = messages[messages.length - 1]?.id === message.id;
  const showTypingIndicator =
    !isUser &&
    isStreaming &&
    isLastMessage &&
    !message.content &&
    !message.reasoning &&
    (!message.toolCalls || message.toolCalls.length === 0);
  const showReasoningStreaming =
    !isUser && isStreaming && isLastMessage && !!message.reasoning && !message.content;

  return (
    <div className={cn("my-3 flex", isUser ? "justify-end" : "justify-start")}>
      <div className={cn(
        "max-w-2xl rounded-lg px-3 py-2",
        isUser ? "bg-blue-600 text-white" : "bg-gray-100 text-gray-900",
      )}>
        {!isUser && message.reasoning && (
          <details className="mb-2 group" open={showReasoningStreaming}>
            <summary className="cursor-pointer text-xs text-muted-foreground hover:text-foreground select-none">
              <span className="inline-block transition-transform group-open:rotate-90">▸</span>
              <span className="ml-1">
                {showReasoningStreaming
                  ? `思考中... (${message.reasoning.length} 字)`
                  : `思考过程 (${message.reasoning.length} 字)`}
              </span>
            </summary>
            <div className="mt-2 px-3 py-2 bg-muted/50 border-l-2 border-muted-foreground/30 text-xs text-muted-foreground whitespace-pre-wrap font-mono leading-relaxed">
              {message.reasoning}
            </div>
          </details>
        )}
        {!isUser && message.plan && (
          <PlanCard
            plan={message.plan}
            allDone={!isStreaming || !isLastMessage}
          />
        )}
        {message.content && (
          <div className={cn(
            "prose prose-sm max-w-none break-words",
            // tighten chat density
            "prose-p:my-1.5 prose-headings:my-2 prose-ul:my-2 prose-ol:my-2 prose-li:my-0",
            "prose-pre:my-2 prose-pre:bg-slate-900 prose-pre:rounded-md prose-pre:px-3 prose-pre:py-2",
            // ensure block code text is readable on dark pre bg (typography plugin
            // sets code color independently from pre, so override via descendant selector)
            "[&_pre_code]:text-slate-100 [&_pre_code]:bg-transparent [&_pre_code]:font-mono [&_pre_code]:text-xs",
            "prose-code:before:content-none prose-code:after:content-none prose-code:rounded prose-code:px-1 prose-code:py-0.5",
            // colors per bubble
            isUser
              ? "prose-invert prose-code:bg-blue-700/60 prose-a:text-blue-100"
              : "prose-code:bg-slate-200 prose-a:text-blue-700",
          )}>
            <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
          </div>
        )}
        {showTypingIndicator && (
          <div className="flex items-center gap-2 text-muted-foreground text-sm">
            <span className="inline-flex gap-1">
              <span className="h-1.5 w-1.5 bg-current rounded-full animate-bounce [animation-delay:-0.3s]"></span>
              <span className="h-1.5 w-1.5 bg-current rounded-full animate-bounce [animation-delay:-0.15s]"></span>
              <span className="h-1.5 w-1.5 bg-current rounded-full animate-bounce"></span>
            </span>
            <span>正在思考...</span>
          </div>
        )}
        {message.toolCalls?.map((tc) => (
          <ToolCallCard
            key={tc.id}
            name={tc.name}
            args={tc.args}
            status={completedToolCallIds.has(tc.id) ? "done" : "running"}
          />
        ))}
      </div>
    </div>
  );
}
