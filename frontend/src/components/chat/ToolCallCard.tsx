import { Card, CardContent } from "@/components/ui/card";
import { Loader2, Check } from "lucide-react";

type Props = { name: string; args: Record<string, unknown>; status?: "running" | "done" };

export function ToolCallCard({ name, args, status = "done" }: Props) {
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
        <pre className="text-xs text-blue-800 mt-1 whitespace-pre-wrap break-all">
          {JSON.stringify(args, null, 2)}
        </pre>
      </CardContent>
    </Card>
  );
}
