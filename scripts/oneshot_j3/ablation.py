from .config import GROUPS

MODES=['J3','uniform','no_repeat','no_adapt','global'] + [
    op+g for op in ('drop_','only_') for g in GROUPS
] + ['sensor_'+str(i) for i in range(5)] + ['RH','euclidean','audit_scale']
