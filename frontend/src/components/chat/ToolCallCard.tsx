type Props = { name: string; args: Record<string, unknown> };

export function ToolCallCard({ name, args }: Props) {
  return (
    <div className="border rounded-lg p-3 my-2 bg-blue-50 text-sm">
      <div className="font-medium text-blue-900">🔧 调用工具: {name}</div>
      <pre className="text-xs text-blue-800 mt-1 whitespace-pre-wrap break-all">
        {JSON.stringify(args, null, 2)}
      </pre>
    </div>
  );
}
