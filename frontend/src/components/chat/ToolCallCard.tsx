import { Card, CardContent } from "@/components/ui/card";
import { Loader2, Check } from "lucide-react";

type Props = { name: string; args: Record<string, unknown>; status?: "running" | "done" };

export function ToolCallCard({ name, args, status = "done" }: Props) {
  const hasArgs = args && Object.keys(args).length > 0;
  return (
    <Card className="my-2 bg-blue-50/50 border-blue-200">
      <CardContent className="p-3 text-sm">
        <div className="font-medium text-blue-900 flex items-center gap-2">
          {status === "running" ? (
            <Loader2 className="h-3.5 w-3.5 animate-spin" />
          ) : (
            <Check className="h-3.5 w-3.5" />
          )}
          <span>🔧 {status === "running" ? "正在调用" : "调用了"}工具: {name}</span>
        </div>
        {hasArgs && (
          <details className="mt-1 group">
            <summary className="cursor-pointer text-xs text-blue-700 hover:text-blue-900 select-none list-none">
              <span className="inline-block transition-transform group-open:rotate-90">▸</span>
              <span className="ml-1">参数</span>
            </summary>
            <pre className="text-xs text-blue-800 mt-1 whitespace-pre-wrap break-all">
              {JSON.stringify(args, null, 2)}
            </pre>
          </details>
        )}
      </CardContent>
    </Card>
  );
}
