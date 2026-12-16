"""Data-science services backed exclusively by persisted detection records."""

import json
import math
import inspect
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, linkage
from scipy import stats
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.ensemble import AdaBoostClassifier, AdaBoostRegressor, BaggingClassifier, BaggingRegressor, GradientBoostingClassifier, GradientBoostingRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, mean_absolute_error, mean_squared_error, precision_score, r2_score, recall_score, roc_auc_score, roc_curve, silhouette_score
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC, SVR
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor


NUMERIC_COLUMNS = ["confidence", "center_x_px", "center_y_px", "relative_inverse_depth", "depth_reliability", "fps"]
CLASSIFICATION_ALGORITHMS = {
    "decision_tree": DecisionTreeClassifier,
    "random_forest": RandomForestClassifier,
    "knn": KNeighborsClassifier,
    "naive_bayes": GaussianNB,
    "svm": SVC,
    "logistic_regression": LogisticRegression,
    "adaboost": AdaBoostClassifier,
    "bagging": BaggingClassifier,
    "gradient_boosting": GradientBoostingClassifier,
}
REGRESSION_ALGORITHMS = {
    "linear_regression": LinearRegression,
    "multiple_linear_regression": LinearRegression,
    "decision_tree": DecisionTreeRegressor,
    "random_forest": RandomForestRegressor,
    "knn": KNeighborsRegressor,
    "svm": SVR,
    "adaboost": AdaBoostRegressor,
    "bagging": BaggingRegressor,
    "gradient_boosting": GradientBoostingRegressor,
}


def _json_value(value: Any) -> Any:
    if isinstance(value, (np.integer,)): return int(value)
    if isinstance(value, (np.floating,)): return None if not np.isfinite(value) else float(value)
    if isinstance(value, np.ndarray): return [_json_value(item) for item in value.tolist()]
    if isinstance(value, dict): return {str(key): _json_value(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)): return [_json_value(item) for item in value]
    if pd.isna(value): return None
    return value


class AnalyticsError(ValueError):
    pass


class AnalyticsService:
    def __init__(self, csv_path: str | Path, model_dir: str | Path, session_id: str | None = None) -> None:
        self.csv_path = Path(csv_path)
        self.session_id = session_id
        self.model_dir = Path(model_dir)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        self.experiment_path = self.model_dir / "experiments.jsonl"
        self._cache_mtime = -1.0
        self._cache = pd.DataFrame()

    def dataframe(self) -> pd.DataFrame:
        mtime = self.csv_path.stat().st_mtime if self.csv_path.exists() else 0
        if mtime != self._cache_mtime:
            try: frame = pd.read_csv(self.csv_path)
            except (FileNotFoundError, pd.errors.EmptyDataError): frame = pd.DataFrame()
            for column in NUMERIC_COLUMNS:
                if column in frame: frame[column] = pd.to_numeric(frame[column], errors="coerce")
            if "timestamp" in frame: frame["timestamp"] = pd.to_datetime(frame["timestamp"], errors="coerce", utc=True)
            self._cache, self._cache_mtime = frame, mtime
        return self._cache.copy()

    def summary(self) -> dict[str, Any]:
        df = self.dataframe()
        if df.empty:
            return {"total": 0, "current_session": 0, "latest_timestamp": None, "class_distribution": {}, "statistics": {}, "confidence_histogram": [], "fps_trend": [], "frequency": [], "correlation": {"columns": [], "values": []}, "covariance": {"columns": [], "values": []}}
        numeric = df[[c for c in NUMERIC_COLUMNS if c in df]]
        stats_out = {}
        for column in numeric:
            values = numeric[column].dropna()
            stats_out[column] = {"count": len(values), "mean": values.mean() if len(values) else None, "median": values.median() if len(values) else None, "variance": values.var(ddof=1) if len(values)>1 else None, "std_dev": values.std(ddof=1) if len(values)>1 else None, "min": values.min() if len(values) else None, "max": values.max() if len(values) else None, "missing": int(df[column].isna().sum())}
        confidence = df.get("confidence", pd.Series(dtype=float)).dropna()
        hist_counts, hist_edges = np.histogram(confidence, bins=min(10, max(1, int(math.sqrt(len(confidence)))))) if len(confidence) else ([], [])
        histogram = [{"start": float(hist_edges[i]), "end": float(hist_edges[i+1]), "count": int(count)} for i,count in enumerate(hist_counts)]
        timed = df.dropna(subset=["timestamp"]).set_index("timestamp") if "timestamp" in df else pd.DataFrame()
        frequency = [] if timed.empty else [{"time": str(index), "count": int(value)} for index,value in timed.resample("1min").size().tail(60).items()]
        fps_trend = [] if timed.empty or "fps" not in timed else [{"time": str(index), "value": float(value)} for index,value in timed["fps"].resample("1min").mean().dropna().tail(60).items()]
        paired = numeric.dropna(axis=1, how="all")
        corr = paired.corr(min_periods=2) if len(paired.columns) and len(paired)>1 else pd.DataFrame()
        cov = paired.cov(min_periods=2) if len(paired.columns) and len(paired)>1 else pd.DataFrame()
        latest = df["timestamp"].max() if "timestamp" in df else None
        latest_session = self.session_id or str(df.iloc[-1].get("session_id", ""))
        current_session = int((df["session_id"].astype(str) == latest_session).sum()) if "session_id" in df and latest_session and latest_session != "nan" else 0
        return _json_value({"total": len(df), "current_session": current_session, "latest_timestamp": latest.isoformat() if pd.notna(latest) else None, "class_distribution": df.get("object_class", pd.Series(dtype=str)).value_counts().to_dict(), "statistics": stats_out, "confidence_histogram": histogram, "fps_trend": fps_trend, "frequency": frequency, "correlation": {"columns": corr.columns.tolist(), "values": corr.values}, "covariance": {"columns": cov.columns.tolist(), "values": cov.values}})

    def train(self, config: dict[str, Any]) -> dict[str, Any]:
        df = self.dataframe()
        features = list(dict.fromkeys(f for f in config.get("features", []) if f in NUMERIC_COLUMNS))
        target = str(config.get("target", "confidence"))
        task = str(config.get("task", "regression"))
        algorithm = str(config.get("algorithm", "linear_regression"))
        if task not in {"regression", "classification"}: raise AnalyticsError("Task must be regression or classification")
        if not features or target in features: raise AnalyticsError("Select at least one feature distinct from the target")
        if task == "classification":
            if target != "object_class": raise AnalyticsError("Classification is only supported for genuine object_class labels")
            if target not in df or df[target].nunique() < 2: raise AnalyticsError("At least two observed object classes are required for classification")
            algorithms = CLASSIFICATION_ALGORITHMS
        else:
            if target not in NUMERIC_COLUMNS or target not in df: raise AnalyticsError("Choose an available numeric regression target")
            algorithms = REGRESSION_ALGORITHMS
        if algorithm not in algorithms: raise AnalyticsError("Algorithm is not available for this task")
        if algorithm == "multiple_linear_regression" and len(features) < 2:
            raise AnalyticsError("Multiple linear regression requires at least two features")
        columns = features + [target]
        data = df[columns].dropna(subset=[target])
        if len(data) < 10: raise AnalyticsError("At least 10 valid records are required to train a model")
        for feature in features:
            if data[feature].notna().sum() < 2: raise AnalyticsError(f"Feature {feature} requires at least two valid observations")
        if task == "regression" and data[target].nunique() < 2: raise AnalyticsError("Regression target requires at least two distinct observed values")
        if task == "classification" and data[target].value_counts().min() < 2: raise AnalyticsError("Each class requires at least two records")
        try:
            test_size = min(0.4, max(0.1, float(config.get("test_size", 0.2))))
            seed = int(config.get("random_state", 42))
        except (TypeError, ValueError) as exc:
            raise AnalyticsError("Invalid split size or random seed") from exc
        if task == "classification" and math.ceil(len(data)*test_size) < data[target].nunique():
            raise AnalyticsError("Test split must contain at least one record per observed class")
        X_train,X_test,y_train,y_test = train_test_split(data[features],data[target],test_size=test_size,random_state=seed,stratify=data[target] if task=="classification" else None)
        if task == "classification" and (y_train.nunique()<2 or y_test.nunique()<2): raise AnalyticsError("Train and test splits each require at least two observed classes")
        if task == "regression" and y_train.nunique()<2: raise AnalyticsError("Training split lacks target variation")
        params = dict(config.get("parameters") or {})
        allowed = {"n_estimators","max_depth","n_neighbors","C","kernel","learning_rate"}
        params = {k:v for k,v in params.items() if k in allowed}
        unsupported = set(params) - set(inspect.signature(algorithms[algorithm]).parameters)
        if unsupported: raise AnalyticsError(f"Unsupported {algorithm} parameters: {', '.join(sorted(unsupported))}")
        if algorithm in {"random_forest","decision_tree","adaboost","bagging","gradient_boosting"}: params.setdefault("random_state",seed)
        if algorithm == "logistic_regression": params.setdefault("max_iter",1000)
        if algorithm == "svm" and task == "classification": params.setdefault("probability",True)
        try:
            estimator = algorithms[algorithm](**params)
            pipeline = Pipeline([("imputer",SimpleImputer(strategy="median")),("scaler",StandardScaler()),("model",estimator)])
            pipeline.fit(X_train,y_train); prediction = pipeline.predict(X_test)
        except (TypeError, ValueError) as exc:
            raise AnalyticsError(f"Training failed: {exc}") from exc
        if task == "classification":
            classes=sorted(data[target].astype(str).unique().tolist())
            metrics = {"accuracy":accuracy_score(y_test,prediction),"precision":precision_score(y_test,prediction,average="weighted",zero_division=0),"recall":recall_score(y_test,prediction,average="weighted",zero_division=0),"f1":f1_score(y_test,prediction,average="weighted",zero_division=0),"confusion_matrix":confusion_matrix(y_test,prediction,labels=classes).tolist(),"classes":classes}
            if len(classes) == 2 and hasattr(pipeline,"predict_proba"):
                scores=pipeline.predict_proba(X_test)[:,list(pipeline.classes_).index(classes[1])]
                metrics["roc_auc"] = roc_auc_score(y_test,scores)
                fpr,tpr,thresholds=roc_curve(y_test,scores,pos_label=classes[1])
                metrics["roc_curve"]={"fpr":fpr.tolist(),"tpr":tpr.tolist(),"thresholds":[float(v) if np.isfinite(v) else None for v in thresholds]}
        else:
            mse=mean_squared_error(y_test,prediction)
            metrics = {"mae":mean_absolute_error(y_test,prediction),"mse":mse,"rmse":math.sqrt(mse),"r2":r2_score(y_test,prediction) if len(y_test)>1 and y_test.nunique()>1 else None}
        experiment_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        artifact = self.model_dir / f"{experiment_id}_{algorithm}.joblib"; joblib.dump(pipeline,artifact)
        session_ids = sorted(df.loc[data.index, "session_id"].dropna().astype(str).unique().tolist()) if "session_id" in df else []
        result = _json_value({"experiment_id":experiment_id,"timestamp":datetime.now(timezone.utc).isoformat(),"dataset_rows":len(data),"train_rows":len(X_train),"test_rows":len(X_test),"session_ids":session_ids,"features":features,"target":target,"task":task,"algorithm":algorithm,"parameters":params,"test_size":test_size,"random_state":seed,"metrics":metrics,"sample_predictions":[{"actual":a,"predicted":p} for a,p in zip(y_test.head(20),prediction[:20])],"artifact":artifact.name})
        with self.experiment_path.open("a",encoding="utf-8") as handle: handle.write(json.dumps(result)+"\n")
        return result

    def experiments(self, limit: int = 20) -> list[dict[str, Any]]:
        if not self.experiment_path.exists(): return []
        lines = self.experiment_path.read_text(encoding="utf-8").splitlines()
        return [json.loads(line) for line in reversed(lines[-limit:])]

    def cluster(self, config: dict[str, Any]) -> dict[str, Any]:
        df=self.dataframe(); features=list(dict.fromkeys(f for f in config.get("features",[]) if f in NUMERIC_COLUMNS))
        if len(features)<2: raise AnalyticsError("Select at least two numeric features")
        data=df[features].dropna()
        if len(data)<4: raise AnalyticsError("At least four complete records are required")
        try:
            clusters=max(2,min(int(config.get("clusters",3)),min(10,len(data)-1)))
        except (TypeError, ValueError) as exc:
            raise AnalyticsError("Cluster count must be an integer") from exc
        scaled=StandardScaler().fit_transform(data)
        method=str(config.get("method","kmeans"))
        if method not in {"kmeans","hierarchical"}: raise AnalyticsError("Unknown clustering method")
        model=KMeans(n_clusters=clusters,random_state=42,n_init=10) if method=="kmeans" else AgglomerativeClustering(n_clusters=clusters)
        labels=model.fit_predict(scaled); pca=PCA(n_components=2).fit(scaled); points=pca.transform(scaled)
        stats_out=[]
        clustered=data.copy(); clustered["cluster"]=labels
        for label,group in clustered.groupby("cluster"): stats_out.append({"cluster":int(label),"count":len(group),"means":group[features].mean().to_dict(),"scaled_centroid":scaled[labels==label].mean(axis=0).tolist()})
        tree=linkage(scaled,method="ward") if len(data)<=500 else np.empty((0,4))
        dendro=dendrogram(tree,no_plot=True) if len(tree) else {"icoord":[],"dcoord":[]}
        unique=np.unique(labels)
        silhouette=float(silhouette_score(scaled,labels)) if 1<len(unique)<len(data) else None
        return _json_value({"method":method,"features":features,"clusters":clusters,"silhouette_score":silhouette,"explained_variance":pca.explained_variance_ratio_.tolist(),"points":[{"x":point[0],"y":point[1],"cluster":label} for point,label in zip(points,labels)],"statistics":stats_out,"dendrogram_linkage":tree[-100:],"dendrogram":{"x":dendro["icoord"],"y":dendro["dcoord"]}})

    def advanced(self) -> dict[str, Any]:
        df=self.dataframe(); numeric=df[[c for c in NUMERIC_COLUMNS if c in df]].copy()
        complete=numeric.dropna(axis=1,how="all"); result={"rows":len(df),"missing":numeric.isna().sum().to_dict(),"outliers":{},"pca":None,"tests":[]}
        for column in complete:
            values=complete[column].dropna(); q1,q3=values.quantile([.25,.75]); iqr=q3-q1
            z=np.abs(stats.zscore(values,nan_policy="omit")) if len(values)>2 and values.std()>0 else np.array([])
            result["outliers"][column]={"sample_size":len(values),"iqr":int(((values<q1-1.5*iqr)|(values>q3+1.5*iqr)).sum()) if len(values)>=4 else None,"z_score":int((z>3).sum()) if len(values)>2 and values.std()>0 else None}
        pca_data=complete.dropna()
        if len(pca_data)>=3 and len(pca_data.columns)>=2:
            scaled=StandardScaler().fit_transform(pca_data); model=PCA(n_components=2).fit(scaled)
            result["pca"]={"features":pca_data.columns.tolist(),"explained_variance":model.explained_variance_ratio_.tolist(),"components":model.components_.tolist()}
        if "confidence" in df and "session_id" in df:
            confidence = df["confidence"].dropna()
            if 3 <= len(confidence) <= 5000:
                normality = stats.shapiro(confidence)
                result["tests"].append({"name":"Shapiro-Wilk normality: confidence","sample_size":len(confidence),"assumptions":"Independent observations; 3–5000 non-missing confidence values","statistic":normality.statistic,"p_value":normality.pvalue,"valid":True,"interpretation":"Evidence against normality" if normality.pvalue<.05 else "Insufficient evidence against normality"})
            else:
                result["tests"].append({"name":"Shapiro-Wilk normality: confidence","sample_size":len(confidence),"valid":False,"reason":"Requires between 3 and 5,000 confidence observations"})
            groups=[g["confidence"].dropna().values for _,g in df.groupby("session_id") if len(g["confidence"].dropna())>=3]
            if len(groups)==2:
                test=stats.ttest_ind(*groups,equal_var=False); result["tests"].append({"name":"Welch t-test: confidence by session","sample_size":sum(map(len,groups)),"assumptions":"Independent sessions and observations; approximately normal group means","statistic":test.statistic,"p_value":test.pvalue,"valid":bool(np.isfinite(test.pvalue)),"interpretation":"Evidence of different session means" if test.pvalue<.05 else "Insufficient evidence of different session means"})
            elif len(groups)>2:
                test=stats.f_oneway(*groups); result["tests"].append({"name":"ANOVA: confidence by session","sample_size":sum(map(len,groups)),"assumptions":"Independent observations, approximately normal residuals and similar group variances","statistic":test.statistic,"p_value":test.pvalue,"valid":bool(np.isfinite(test.pvalue)),"interpretation":"Evidence of differing session means" if test.pvalue<.05 else "Insufficient evidence of differing session means"})
            else: result["tests"].append({"name":"Confidence by session","sample_size":int(df["confidence"].notna().sum()),"valid":False,"reason":"Requires at least two sessions with three observations each"})
        if "object_class" in df and "session_id" in df:
            contingency = pd.crosstab(df["object_class"], df["session_id"])
            if contingency.shape[0] >= 2 and contingency.shape[1] >= 2 and (stats.contingency.expected_freq(contingency.values) >= 5).all():
                chi = stats.chi2_contingency(contingency)
                result["tests"].append({"name":"Chi-square: object class by session","sample_size":int(contingency.values.sum()),"assumptions":"Independent observations; expected count at least five in every cell","statistic":chi.statistic,"p_value":chi.pvalue,"valid":True,"interpretation":"Evidence of association" if chi.pvalue<.05 else "Insufficient evidence of association"})
            else:
                result["tests"].append({"name":"Chi-square: object class by session","sample_size":int(contingency.values.sum()),"valid":False,"reason":"Requires at least two classes and sessions with expected cell counts of five or more"})
        return _json_value(result)
