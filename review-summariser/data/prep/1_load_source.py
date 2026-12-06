"""Step 1 of how data/reviews.csv was made (kept for transparency; not needed to run the tool).

Loads data1000.pkl from https://github.com/jniimi/tripadvisor_dataset with an unpickler that
only allows the pandas/numpy classes the file needs, because loading an unknown pickle can run code.
Usage: python 1_load_source.py data1000.pkl data1000.json   (needs pandas and numpy)
"""
import pickle, sys, io
ALLOWED = {
 ("pandas.core.frame","DataFrame"),("pandas.core.internals.managers","BlockManager"),
 ("pandas._libs.internals","_unpickle_block"),("pandas._libs.arrays","__pyx_unpickle_NDArrayBacked"),
 ("pandas.core.arrays.datetimes","DatetimeArray"),("numpy","dtype"),("numpy.core.multiarray","_reconstruct"),
 ("numpy","ndarray"),("builtins","slice"),("numpy.core.numeric","_frombuffer"),
 ("pandas.core.indexes.base","_new_Index"),("pandas.core.indexes.base","Index"),
 ("pandas.core.indexes.range","RangeIndex"),("pandas._libs.internals","BlockPlacement"),
}
class R(pickle.Unpickler):
    def find_class(self, module, name):
        m = module.replace("numpy._core","numpy.core")
        if (m, name) not in ALLOWED:
            raise pickle.UnpicklingError(f"blocked {module}.{name}")
        if module.startswith("numpy.core"):
            try: return super().find_class(module.replace("numpy.core","numpy._core"), name)
            except Exception: pass
        return super().find_class(module, name)
df = R(open(sys.argv[1],"rb")).load()
df.to_json(sys.argv[2], orient="records", date_format="iso", force_ascii=False)
print(df.shape, list(df.columns))
