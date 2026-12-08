import pymeshlab
try:
    pymeshlab.print_filter_parameter_list('apply_scalar_smoothing_per_vertex')
except Exception as e:
    print(f"Error: {e}")
