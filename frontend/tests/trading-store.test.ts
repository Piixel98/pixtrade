import { act } from "@testing-library/react";

import { useTradingStore } from "@/stores/trading-store";

describe("trading store", () => {
  it("toggles kill switch state", () => {
    act(() => useTradingStore.getState().setKillSwitch(true));

    expect(useTradingStore.getState().killSwitch).toBe(true);
  });
});

