import { render, screen } from "@testing-library/react";
import React from "react";

import { StrategyForm } from "@/features/strategies/strategy-form";

describe("StrategyForm", () => {
  it("renders validation-ready strategy controls", () => {
    render(<StrategyForm />);

    expect(screen.getByLabelText("Strategy")).toBeInTheDocument();
    expect(screen.getByLabelText("Symbol")).toHaveValue("EUR_USD");
  });
});

