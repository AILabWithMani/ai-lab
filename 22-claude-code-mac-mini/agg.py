import json,glob,sys
for arm in sys.argv[1:]:
    R=[json.load(open(p)) for p in glob.glob(f"runs/{arm}/*/result.json")]
    n=len(R); m=sum(r["wall_s"] for r in R)/n/60
    print(arm, f"{sum(r['passed'] for r in R)}/{n}", f"min {m:.2f}", f"all10 {m*10:.1f}", f"turns {sum(r['turns'] or 0 for r in R)/n:.1f}",
      f"out {sum((r['usage'] or {}).get('output_tokens',0) for r in R)/n:.0f}")
    big=sorted(R,key=lambda r:-r["turns"])[:3]; print("  most turns:",[(r["task"],r["trial"],r["turns"],round(r["wall_s"]/60,1),r["passed"]) for r in big])
