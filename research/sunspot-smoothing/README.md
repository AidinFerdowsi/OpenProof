# Does changing the smoothing rule move the apparent solar maximum?

Estimate the peak month in each of two fixed windows of solar activity. Compare the published sunspot smoothing rule with a simple centered average that gives every month equal weight.

## How to investigate

Use SILSO version 2 monthly total sunspot numbers. Select peak months in January 1997–December 2007 and January 2009–December 2018. Include six additional input months on each side so both methods can evaluate the same centers. Exclude any window containing missing observations.

For one method use weights ½ on each endpoint and 1 on the eleven interior months, then divide by 12. For the second use thirteen equal weights and divide by 13. Compare the peak values and report every tied month. Cross-check the first series against SILSO’s published values, allowing for rounding.

A smoothed maximum depends on the filter and the chosen dates. Keep the result specific to these intervals. Credit WDC-SILSO, Royal Observatory of Belgium, Brussels, and preserve its published data terms when preparing inputs.

## First contributions

- **Check a 13-month smoothing calculation by hand** — Choose one center month in 2014. Show the thirteen monthly inputs, the half-weighted endpoint calculation and the published smoothed value. Record any rounding difference and cite the SILSO data version.
- **Specify how to compare solar peak months** — Propose a reproduction protocol with both windows, a rule for missing values and a tie policy. Test both filters on a constant series and a series with a single elevated endpoint. Explain how the example affects the peak date.

## Sources

- [World Data Center SILSO, sunspot number series](https://www.sidc.be/SILSO/datafiles)
- [SILSO, monthly mean total sunspot number](https://www.sidc.be/SILSO/infosnmtot)
- [SILSO, 13-month smoothed total sunspot number](https://www.sidc.be/SILSO/infosnmstot)
