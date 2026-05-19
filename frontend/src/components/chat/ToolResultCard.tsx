type Props = { result: Record<string, unknown> };

function isPropertyResult(r: Record<string, unknown>): boolean {
  return "length" in r && "molecular_weight" in r;
}

export function ToolResultCard({ result }: Props) {
  if (isPropertyResult(result)) {
    return (
      <div className="border rounded-lg p-3 my-2 bg-green-50 text-sm">
        <div className="font-medium text-green-900 mb-2">🧬 蛋白性质</div>
        <div className="grid grid-cols-2 gap-1 text-green-800">
          <div>长度</div><div>{String(result.length)}</div>
          <div>分子量 (Da)</div><div>{Number(result.molecular_weight).toFixed(1)}</div>
          <div>等电点 (pI)</div><div>{Number(result.isoelectric_point).toFixed(2)}</div>
          <div>疏水性 (GRAVY)</div><div>{Number(result.hydrophobicity).toFixed(3)}</div>
        </div>
        {Array.isArray(result.warnings) && (result.warnings as string[]).length > 0 && (
          <div className="mt-2 text-amber-700 text-xs">⚠ {(result.warnings as string[]).join("; ")}</div>
        )}
      </div>
    );
  }
  return (
    <div className="border rounded-lg p-3 my-2 bg-gray-50 text-xs">
      <pre className="whitespace-pre-wrap break-all">{JSON.stringify(result, null, 2)}</pre>
    </div>
  );
}
