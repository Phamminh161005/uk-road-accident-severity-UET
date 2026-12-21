"""Pre-policy-only local synthetic comparison for Wales."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize

from src.config import POLICY_DATE, PROCESSED_DIR, REPORTS_DIR, YEARS

OUT = REPORTS_DIR / "causal" / "local_control"
MONTHS = pd.period_range(f"{min(YEARS)}-01",f"{max(YEARS)}-12",freq="M")
POLICY = pd.Period(POLICY_DATE,freq="M")
TRAIN = MONTHS.year <= 2022
PRE = MONTHS < POLICY
VALIDATE = PRE & ~TRAIN
POST = MONTHS > POLICY
MATCH_FIELDS = ["urban", "speed_20_30"]
CAP = .25
PENALTY = .05


def weights_for(x, y):
    """Fit constrained least squares plus a quadratic weight penalty."""
    n = x.shape[1]
    start = np.full(n,1/n)
    if start.max() > CAP:
        raise ValueError("Too few eligible donor areas")
    def objective(w):
        residual = x @ w-y
        return residual @ residual + PENALTY*(w @ w)
    def gradient(w):
        return 2*(x.T @ (x @ w-y) + PENALTY*w)
    result = minimize(objective,start,jac=gradient,method="SLSQP",
                      bounds=[(0,CAP)]*n,
                      constraints={"type":"eq","fun":lambda w:w.sum()-1,
                                   "jac":lambda w:np.ones_like(w)},
                      options={"ftol":1e-12,"maxiter":1000})
    if not result.success or not np.isclose(result.x.sum(),1):
        raise ValueError(f"Invalid donor fit: {result.message}")
    return result.x


def measure(wales, control):
    gap = wales-control
    return {
        "train_rmse": np.sqrt(np.mean(gap[TRAIN] ** 2)),
        "validation_rmse": np.sqrt(np.mean(gap[VALIDATE] ** 2)),
        "pre_gap": gap[PRE].mean(),
        "post_gap": gap[POST].mean(),
        "observed": wales[POST].mean(),
        "expected": control[POST].mean() + gap[PRE].mean(),
        "difference": gap[POST].mean() - gap[PRE].mean(),
    }


def main():
    authority="local_authority_highway_current"
    cols=["date","local_authority_ons_district",authority,"police_force",
          "ksi_adj","urban_or_rural_area","speed_limit"]
    data=pd.read_parquet(PROCESSED_DIR/"collision_analysis.parquet",columns=cols)
    data["month"]=data.date.dt.to_period("M")
    data["urban"]=data.urban_or_rural_area.eq("Urban").where(data.urban_or_rural_area.notna()).astype("Float64")
    data["speed_20_30"]=data.speed_limit.isin([20,30]).where(data.speed_limit.notna()).astype("Float64")
    place=data.local_authority_ons_district.str[0]
    england=data.loc[place.eq("E")]
    wales=data.loc[place.eq("W")]
    if not (england[authority].str.startswith("E").fillna(False) | england[authority].eq("-1")).all():
        raise ValueError("Review English highway authority codes")
    donors = england.loc[england[authority].str.startswith("E").fillna(False)]
    print(f"Excluded {len(england)-len(donors)} unknown donor authority codes")
    def series(frame):
        return frame.groupby("month").ksi_adj.sum().reindex(MONTHS,fill_value=0).to_numpy()

    matrix=(donors.groupby(["month",authority]).ksi_adj.sum().unstack(fill_value=0)
            .reindex(MONTHS,fill_value=0))
    candidates=matrix.loc[:,matrix.loc[TRAIN].mean().ge(10)]
    donor_base=candidates.loc[TRAIN].mean()
    normalized=candidates/donor_base
    england_series=series(england)
    characteristics=(donors.loc[donors.month.isin(MONTHS[TRAIN])]
                     .groupby(authority)[MATCH_FIELDS].mean().loc[candidates.columns])
    metrics, weights, profile, time_series=[],[],[],[]
    for scope, frame in [("all_wales",wales),("exclude_dyfed_powys",wales.loc[wales.police_force.ne("Dyfed-Powys")])]:
        y=series(frame)
        scale=y[TRAIN].mean()
        attrs=frame.loc[frame.month.isin(MONTHS[TRAIN]),MATCH_FIELDS].mean().to_numpy(dtype=float)
        x=np.vstack([normalized.loc[TRAIN].to_numpy()/np.sqrt(TRAIN.sum()),
                     characteristics.to_numpy(dtype=float).T])
        goal=np.r_[y[TRAIN]/scale/np.sqrt(TRAIN.sum()),attrs]
        w=weights_for(x,goal)
        national=england_series*(scale/england_series[TRAIN].mean())
        synthetic=scale*(normalized.to_numpy() @ w)
        for label, control in [("england",national),("synthetic",synthetic)]:
            metrics.append(dict(scope=scope,control=label,**measure(y,control)))
        weights.extend(
            {
                "scope": scope,
                "authority": code,
                "weight": value,
                "pre_monthly_ksi": donor_base[code],
            }
            for code, value in zip(candidates.columns, w, strict=True)
        )
        profile.extend(
            {
                "scope": scope,
                "characteristic": k,
                "wales": attrs[i],
                "synthetic": w @ characteristics[k].to_numpy(dtype=float),
                "england": england.loc[england.month.isin(MONTHS[TRAIN]), k].mean(),
            }
            for i, k in enumerate(MATCH_FIELDS)
        )
        time_series.append(
            pd.DataFrame(
                {
                    "scope": scope,
                    "month": MONTHS.astype(str),
                    "wales": y,
                    "england": national,
                    "synthetic": synthetic,
                }
            )
        )
    OUT.mkdir(parents=True,exist_ok=True)
    for name, table in [("comparison",pd.DataFrame(metrics)),("weights",pd.DataFrame(weights)),
                        ("profile",pd.DataFrame(profile)),("monthly",pd.concat(time_series))]:
        table.to_csv(OUT/f"{name}.csv",index=False)


if __name__=="__main__":
    main()
