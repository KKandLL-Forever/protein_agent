import { toast } from "sonner";
import { StructureViewer } from "./StructureViewer";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";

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
  toast.success("PDB 已下载");
}

export function ToolResultCard({ result }: Props) {
  if (isStructureResult(result)) {
    const pdb = String(result.pdb);
    const sequence = String(result.sequence ?? "structure");
    const plddtMean = Number(result.plddt_mean);
    const backend = String(result.backend);
    const warnings = Array.isArray(result.warnings) ? (result.warnings as string[]) : [];
    return (
      <Card className="my-2 bg-indigo-50/50 border-indigo-200">
        <CardHeader className="flex flex-row items-center justify-between space-y-0 p-3">
          <CardTitle className="text-sm text-indigo-900 font-medium">🧬 3D 结构预测</CardTitle>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button variant="outline" size="sm" onClick={() => downloadPdb(pdb, sequence)}>
                下载 .pdb
              </Button>
            </TooltipTrigger>
            <TooltipContent>保存结构为 .pdb 文件,可在 PyMOL/ChimeraX 中打开</TooltipContent>
          </Tooltip>
        </CardHeader>
        <CardContent className="p-3 pt-0 text-sm">
          <StructureViewer pdb={pdb} />
          <div className="mt-2 text-indigo-800 text-xs">
            pLDDT 均值: {plddtMean.toFixed(1)} · backend: {backend}
          </div>
          {warnings.length > 0 && (
            <div className="mt-1 text-amber-700 text-xs">⚠ {warnings.join("; ")}</div>
          )}
        </CardContent>
      </Card>
    );
  }

  if (isPropertyResult(result)) {
    return (
      <Card className="my-2 bg-green-50/50 border-green-200">
        <CardHeader className="p-3">
          <CardTitle className="text-sm text-green-900 font-medium">🧬 蛋白性质</CardTitle>
        </CardHeader>
        <CardContent className="p-3 pt-0 text-sm">
          <div className="grid grid-cols-2 gap-1 text-green-800">
            <div>长度</div><div>{String(result.length)}</div>
            <div>分子量 (Da)</div><div>{Number(result.molecular_weight).toFixed(1)}</div>
            <div>等电点 (pI)</div><div>{Number(result.isoelectric_point).toFixed(2)}</div>
            <div>疏水性 (GRAVY)</div><div>{Number(result.hydrophobicity).toFixed(3)}</div>
          </div>
          {Array.isArray(result.warnings) && (result.warnings as string[]).length > 0 && (
            <div className="mt-2 text-amber-700 text-xs">⚠ {(result.warnings as string[]).join("; ")}</div>
          )}
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="my-2">
      <CardContent className="p-3 text-xs">
        <pre className="whitespace-pre-wrap break-all">{JSON.stringify(result, null, 2)}</pre>
      </CardContent>
    </Card>
  );
}
