import { useEffect, useRef } from "react";

type Props = {
  pdb: string;
  plddtPerResidue?: number[];
};

declare global {
  interface Window {
    $3Dmol: any;
  }
}

export function StructureViewer({ pdb }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let viewer: any = null;
    let cancelled = false;

    (async () => {
      const mod: any = await import("3dmol");
      if (cancelled || !containerRef.current) return;
      const $3Dmol = mod.default ?? mod;
      viewer = $3Dmol.createViewer(containerRef.current, { backgroundColor: "white" });
      viewer.addModel(pdb, "pdb");
      // color by B-factor (ESMFold writes pLDDT here): 90+ blue, 70-90 cyan, 50-70 yellow, <50 orange
      const colorByPLDDT = (atom: any) => {
        const b = atom.b ?? 0;
        if (b >= 90) return "#0053d6";
        if (b >= 70) return "#65cbf3";
        if (b >= 50) return "#ffdb13";
        return "#ff7d45";
      };
      // cartoon for real ESMFold PDB (needs full backbone N/CA/C/O atoms),
      // sphere as fallback so CA-only mock PDBs still show something.
      viewer.setStyle({}, {
        cartoon: { colorfunc: colorByPLDDT },
        sphere: { colorfunc: colorByPLDDT, radius: 0.5 },
      });
      viewer.zoomTo();
      viewer.render();
    })();

    return () => {
      cancelled = true;
      try { viewer?.removeAllModels?.(); } catch { /* noop */ }
    };
  }, [pdb]);

  return (
    <div
      ref={containerRef}
      className="relative w-full h-96 border rounded bg-white"
      style={{ minHeight: 384 }}
    />
  );
}
