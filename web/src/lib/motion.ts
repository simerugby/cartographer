// Motion language (ui-design-system §7). Motion uses SECONDS. transform/opacity only.
export const dur = { instant: 0, fast: 0.12, base: 0.18, slow: 0.26, deliberate: 0.32 } as const;

export const ease = {
  out: [0.4, 0, 0.2, 1] as [number, number, number, number],
  expoOut: [0.16, 1, 0.3, 1] as [number, number, number, number],
  inOut: [0.65, 0, 0.35, 1] as [number, number, number, number],
  in: [0.4, 0, 1, 1] as [number, number, number, number],
};

export const spring = {
  snappy: { type: "spring", visualDuration: 0.22, bounce: 0.18 } as const,
  thunk: { type: "spring", stiffness: 520, damping: 30, mass: 1.1 } as const,
  settle: { type: "spring", visualDuration: 0.3, bounce: 0 } as const,
};
