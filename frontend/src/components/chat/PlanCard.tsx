import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Check, Circle } from "lucide-react";
import type { Plan } from "../../types/events";

type Props = { plan: Plan; allDone?: boolean };

export function PlanCard({ plan, allDone = false }: Props) {
  return (
    <Card className="my-2 bg-amber-50/50 border-amber-200">
      <CardHeader className="p-3 pb-2">
        <CardTitle className="text-sm text-amber-900 font-medium flex items-center gap-2">
          📋 执行计划
        </CardTitle>
        {plan.rationale && (
          <p className="text-xs text-amber-800/80 mt-1">{plan.rationale}</p>
        )}
      </CardHeader>
      <CardContent className="p-3 pt-0">
        <ol className="space-y-1.5">
          {plan.steps.map((step, idx) => (
            <li
              key={idx}
              className="flex items-start gap-2 text-sm text-amber-900"
            >
              {allDone ? (
                <Check className="h-4 w-4 mt-0.5 text-green-600 flex-shrink-0" />
              ) : (
                <Circle className="h-4 w-4 mt-0.5 text-amber-400 flex-shrink-0" />
              )}
              <span>
                <span className="font-medium">{idx + 1}.</span>{" "}
                {step.description}
                {step.tool_hint && (
                  <code className="ml-1 text-xs bg-amber-100 text-amber-700 px-1 py-0.5 rounded">
                    {step.tool_hint}
                  </code>
                )}
              </span>
            </li>
          ))}
        </ol>
      </CardContent>
    </Card>
  );
}
