"""Reference classifiers for environments without scikit-learn.

The forest uses weighted Gini CART trees, bootstrap rows and random candidate
features at each split. Its predictions need not match sklearn's implementation
because the random sequences and tie-breaking are different.
"""
from dataclasses import dataclass

import numpy as np


def weights(y, class_weight):
    if class_weight == "balanced":
        return len(y) / (2 * np.bincount(y)[y])
    return np.ones(len(y))


def sigmoid(x):
    return np.exp(-np.logaddexp(0, -x))


class StandardizedLogistic:
    def __init__(self, C, class_weight):
        self.C = C
        self.class_weight = class_weight

    def fit(self, x, y):
        x, y = np.asarray(x), np.asarray(y, dtype=int)
        self.n_samples_seen_ = len(x)
        self.mean_, sd = x.mean(axis=0), x.std(axis=0)
        self.scale_ = np.where(sd > 0, sd, 1)
        design = np.column_stack([np.ones(len(x)), (x - self.mean_) / self.scale_])
        case_weights = weights(y, self.class_weight)
        penalty = np.r_[0., np.full(x.shape[1], 1 / self.C)]
        beta = np.zeros(design.shape[1])

        def loss(z, params):
            return (case_weights * (np.logaddexp(0, z) - y * z)).sum() + np.dot(penalty, params ** 2) / 2

        for step in range(100):
            z = design @ beta
            p = sigmoid(z)
            gradient = design.T @ (case_weights * (p - y)) + penalty * beta
            if np.abs(gradient).max() < 1e-7:
                break
            curvature = case_weights * p * (1 - p)
            hessian = (design.T * curvature) @ design + np.diag(penalty)
            direction = np.linalg.solve(hessian, gradient)
            trial = beta - direction
            while loss(design @ trial, trial) > loss(z, beta):
                direction *= .5
                trial = beta - direction
            beta = trial
        else:
            raise RuntimeError("Reference logistic regression failed to converge")
        self.intercept_, self.coef_ = beta[0], beta[1:].reshape(1, -1)
        return self

    @property
    def named_steps(self):
        return {"scale": self, "classifier": self}

    def predict_proba(self, x):
        p = sigmoid(self.intercept_ + ((np.asarray(x) - self.mean_) / self.scale_) @ self.coef_[0])
        return np.column_stack([1 - p, p])


@dataclass
class TreeNode:
    probability: float
    feature: int = -1
    threshold: float = 0.
    left: "TreeNode | None" = None
    right: "TreeNode | None" = None


class RandomForestClassifier:
    def __init__(self, n_estimators, max_depth, min_samples_leaf, class_weight, random_state):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.class_weight = class_weight
        self.random_state = random_state

    def fit(self, x, y):
        x, y = np.asarray(x), np.asarray(y, dtype=int)
        rng = np.random.default_rng(self.random_state)
        dimension = x.shape[1]
        max_features = max(1, int(np.sqrt(dimension)))
        sample_weights = weights(y, self.class_weight)
        weighted_pos = y * sample_weights

        def grow(indices, depth):
            w = sample_weights[indices].sum()
            pos = weighted_pos[indices].sum()
            node = TreeNode(pos / w)
            n = len(indices)
            leaf = self.min_samples_leaf
            if depth == self.max_depth or n < 2 * leaf or np.unique(y[indices]).size == 1:
                return node
            best_loss = pos * (w - pos) / w
            best_split = None
            for feature in rng.choice(dimension, size=max_features, replace=False):
                order = indices[np.argsort(x[indices, feature], kind="stable")]
                values = x[order, feature]
                eligible = np.flatnonzero(values[leaf - 1:n - leaf] < values[leaf:n - leaf + 1]) + leaf - 1
                if not len(eligible):
                    continue
                left_w = np.cumsum(sample_weights[order])[eligible]
                left_p = np.cumsum(weighted_pos[order])[eligible]
                right_w, right_p = w - left_w, pos - left_p
                # Weighted Gini totals, with a common factor of two omitted.
                loss = left_p * (left_w - left_p) / left_w + right_p * (right_w - right_p) / right_w
                winner = int(loss.argmin())
                if loss[winner] < best_loss - 1e-10:
                    best_loss = loss[winner]
                    boundary = eligible[winner]
                    threshold = (values[boundary] + values[boundary + 1]) / 2
                    best_split = feature, threshold, order[:boundary + 1], order[boundary + 1:]
            if best_split is not None:
                node.feature, node.threshold, left, right = best_split
                node.left = grow(left, depth + 1)
                node.right = grow(right, depth + 1)
            return node

        self.trees_ = [grow(rng.integers(0, len(x), len(x)), 0) for _ in range(self.n_estimators)]
        return self

    def predict_proba(self, x):
        x = np.asarray(x)
        summed = np.zeros(len(x))
        rows = np.arange(len(x))

        def accumulate(node, indices):
            if not len(indices):
                return
            if node.feature == -1:
                summed[indices] += node.probability
                return
            left = x[indices, node.feature] <= node.threshold
            accumulate(node.left, indices[left])
            accumulate(node.right, indices[~left])

        for tree in self.trees_:
            accumulate(tree, rows)
        p = summed / len(self.trees_)
        return np.column_stack([1 - p, p])
