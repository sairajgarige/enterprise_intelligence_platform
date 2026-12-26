/** Shared Recharts styling tokens for the dark-first design system. */

export const CHART_COLORS = {
  violet: "#8B5CF6",
  lavender: "#A78BFA",
  cyan: "#22D3EE",
  emerald: "#34D399",
  amber: "#FBBF24",
  coral: "#FB7185",
  slate: "#71717A",
  grid: "rgba(255,255,255,0.06)",
  axisText: "#71717A",
  background: "#18181F",
} as const;

export const SENTIMENT_CHART_COLORS: Record<string, string> = {
  positive: CHART_COLORS.emerald,
  neutral: "#71717A",
  negative: CHART_COLORS.coral,
};

export const DARK_TOOLTIP_STYLE = {
  contentStyle: {
    backgroundColor: "#15151B",
    border: "1px solid rgba(255,255,255,0.12)",
    borderRadius: "10px",
    color: "#F4F4F5",
    fontSize: "12px",
    boxShadow: "0 16px 40px -12px rgba(0,0,0,0.8)",
    padding: "8px 12px",
  },
  labelStyle: {
    color: "#A1A1AA",
    fontSize: "11px",
    marginBottom: "4px",
  },
  itemStyle: {
    color: "#F4F4F5",
    padding: "1px 0",
  },
  cursor: {
    fill: "rgba(139,92,246,0.08)",
    stroke: "rgba(255,255,255,0.12)",
  },
} as const;

export const DARK_AXIS_TICK = {
  fill: CHART_COLORS.axisText,
  fontSize: 11,
};

export const DARK_AXIS_LINE = {
  stroke: "rgba(255,255,255,0.08)",
};
