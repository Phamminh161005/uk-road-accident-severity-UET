"""RQ4 checks for seasonality, autocorrelation and severity measurement."""
import numpy as np
import pandas as pd
from scipy.stats import t

from src.causal.did import ROOT, estimate
from src.config import PROCESSED_DIR

OUT = ROOT / "diagnostics"


def fit_gap(pair, seasonal, lag=3):
    pre = pair.event_time.lt(0).to_numpy()
    ty = pair.Wales.to_numpy()
    cy = pair.England.to_numpy()
    base = cy[pre].mean()
    scale = ty[pre].mean()/base
    gap = ty-scale*cy
    effects = pd.get_dummies(pair.month.dt.month, drop_first=True, dtype=float).to_numpy()
    x = np.column_stack([np.ones(len(gap)), ~pre, effects] if seasonal
                        else [np.ones(len(gap)), ~pre])
    beta, *_ = np.linalg.lstsq(x, gap, rcond=None)
    resid = gap-x@beta
    contrast = x@np.linalg.inv(x.T@x)[:,1]
    # Delta term for the scale fitted from the pre-period means.
    influence = contrast*resid
    influence[pre] -= (contrast@cy)*(gap[pre]-gap[pre].mean())/(pre.sum()*base)
    calendar = pair.event_time.to_numpy()
    scores = pd.Series(influence,index=calendar).reindex(
        range(calendar.min(),calendar.max()+1),fill_value=0).to_numpy()
    variance = scores@scores + 2*sum(
        (1-k/(lag+1))*(scores[k:]@scores[:-k]) for k in range(1,lag+1))
    df=len(gap)-x.shape[1]
    width=t.ppf(.975,df)*np.sqrt(max(variance,0)*len(gap)/df)
    return {
        "estimate": beta[1],
        "low": beta[1] - width,
        "high": beta[1] + width,
        "n_pre": pre.sum(),
        "n_post": (~pre).sum(),
        "scale": scale,
        "hac_lag": lag,
    }, resid


def residual_correlations(calendar, residual):
    series=pd.Series(residual,index=calendar)
    rows=[]
    for lag in range(1,13):
        paired=pd.concat([series.rename("now"), pd.Series(residual,index=calendar+lag,name="past")],
                         axis=1).dropna()
        rows.append({"lag": lag, "pairs": len(paired), "correlation": paired.now.corr(paired.past)})
    return rows


def measurement_tables(pair_by_metric):
    d=pd.read_parquet(PROCESSED_DIR/"collision_analysis.parquet",columns=[
        "date","local_authority_ons_district","police_force","ksi_raw","ksi_adj"])
    d["place"]=d.local_authority_ons_district.str[0].map({"W":"Wales","E":"England"})
    d=d.loc[d.place.notna() & ~d.date.between("2023-09-01","2023-09-30")].copy()
    d["phase"]=np.where(d.date.lt("2023-09-01"),"pre","post")
    d["adjustment"]=d.ksi_adj-d.ksi_raw
    tables=[]
    for by in [["place","phase"],["place","phase","police_force"]]:
        g=d.groupby(by,observed=True).agg(n=("adjustment","size"),raw=("ksi_raw","sum"),
            adjusted=("ksi_adj","sum"),adjustment=("adjustment","sum")).reset_index()
        g["months"]=g.phase.map({"pre":32,"post":27})
        for col in ["raw","adjusted","adjustment"]:
            g[f"{col}_per_month"]=g[col]/g.months
        tables.append(g)
    national,force=tables
    # A force with no recorded cases in one period contributes zero to that area's sum.
    difference=force.pivot(index=["place","police_force"],columns="phase",
                           values="adjustment_per_month").fillna(0).reset_index()
    difference["post_minus_pre"]=difference.post-difference.pre
    for outcome in ["raw","adj"]:
        col="raw" if outcome=="raw" else "adjusted"
        ref=pair_by_metric[f"n_ksi_{outcome}"].set_index("event_time")
        for r in national.itertuples():
            values=ref.loc[ref.index<0 if r.phase=="pre" else ref.index>0,r.place]
            assert np.isclose(values.mean(),getattr(r,col+"_per_month"))
    adj=estimate(pair_by_metric["n_ksi_adj"].set_index("event_time"),True)
    raw=estimate(pair_by_metric["n_ksi_raw"].set_index("event_time"),True)
    bridge=[]
    for name,r in [("raw",raw),("adjusted",adj)]:
        bridge.append(
            {
                "outcome": name,
                "wales_pre": r["w_pre"],
                "wales_post": r["w_post"],
                "wales_change": r["w_post"] - r["w_pre"],
                "expected_change": r["expected"] - r["w_pre"],
                "did": r["did"],
            }
        )
    bridge.append(dict(outcome="adjusted_minus_raw",
                       **{k:bridge[1][k]-bridge[0][k] for k in bridge[0] if k!="outcome"}))
    assert np.isclose(bridge[-1]["wales_change"]-bridge[-1]["expected_change"],bridge[-1]["did"])
    return national,force,difference,pd.DataFrame(bridge)


def main():
    panel=pd.read_parquet(ROOT/"rq4_monthly.parquet").query("scope=='all_roads' and phase!='transition'")
    pairs={}
    for metric in ["n_ksi_adj","n_ksi_raw"]:
        pairs[metric]=panel.pivot(index=["event_time","month"],columns="country",
                                  values=metric).reset_index().sort_values("event_time")
    pair=pairs["n_ksi_adj"]
    ref=estimate(pair.set_index("event_time"),True)
    models,acf=[],[]
    for seasonal in (False,True):
        name="month_of_year" if seasonal else "original"
        result,resid=fit_gap(pair,seasonal)
        if not seasonal:
            assert np.allclose([result["estimate"],result["low"],result["high"]],
                               [ref["did"],ref["low"],ref["high"]])
        models.append(dict(model=name,**result))
        acf.extend(dict(model=name,**r) for r in residual_correlations(pair.event_time.to_numpy(),resid))
    national,force,changes,bridge=measurement_tables(pairs)
    OUT.mkdir(parents=True,exist_ok=True)
    for name,frame in [("seasonality",pd.DataFrame(models)),("residual_acf",pd.DataFrame(acf)),
                       ("measurement_country",national),("measurement_force",force),
                       ("measurement_force_change",changes),("measurement_bridge",bridge)]:
        frame.to_csv(OUT/f"{name}.csv",index=False)


if __name__ == "__main__":
    main()
