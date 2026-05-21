import { Card, CardContent } from "@/components/ui/card";

type Props = { name: string; args: Record<string, unknown> };

export function ToolCallCard({ name, args }: Props) {
  return (
    <Card className="my-2 bg-blue-50/50 border-blue-200">
      <CardContent className="p-3 text-sm">
        <div className="font-medium text-blue-900">🔧 调用工具: {name}</div>
        <pre className="text-xs text-blue-800 mt-1 whitespace-pre-wrap break-all">
          {JSON.stringify(args, null, 2)}
        </pre>
      </CardContent>
    </Card>
  );
}
