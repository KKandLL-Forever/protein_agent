import { StructureViewer } from "./StructureViewer";

type Props = { result: Record<string, unknown> };

function isPropertyResult(r: Record<string, unknown>): boolean {
  return "length" in r && "molecular_weight" in r;
}

function isStructureResult(r: Record<string, unknown>): boolean {
  return "pdb" in r && "plddt_mean" in r;
}

function downloadPdb(pdb: string, sequence: string) {
  const blob = new Blob([pdb], { type: "chemical/x-pdb" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = `${sequence.slice(0, 8)}.pdb`;
  a.click();
  URL.revokeObjectURL(url);
}

export function ToolResultCard({ result }: Props) {
  if (isStructureResult(result)) {
    const pdb = String(result.pdb);
    const sequence = String(result.sequence ?? "structure");
    const plddtMean = Number(result.plddt_mean);
    const backend = String(result.backend);
    const warnings = Array.isArray(result.warnings) ? (result.warnings as string[]) : [];

    return (
      <div className="border rounded-lg p-3 my-2 bg-indigo-50 text-sm">
        <div className="font-medium text-indigo-900 mb-2 flex items-center justify-between">
          <span>🧬 3D 结构预测</span>
          <button
            onClick={() => downloadPdb(pdb, sequence)}
            className="text-xs px-2 py-1 border border-indigo-300 rounded hover:bg-indigo-100"
          >
            下载 .pdb
          </button>
        </div>
        <StructureViewer pdb={pdb} />
        <div className="mt-2 text-indigo-800 text-xs">
          pLDDT 均值: {plddtMean.toFixed(1)} · backend: {backend}
        </div>
        {warnings.length > 0 && (
          <div className="mt-1 text-amber-700 text-xs">⚠ {warnings.join("; ")}</div>
        )}
      </div>
    );
  }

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
