from pathlib import Path

p = Path("tests/benchmark.cc")
s = p.read_text()

s = s.replace(
    """    for (int d = 0; d < N1; d++) {
      if(random_colors)
        color[d] = Philox_2x32<>::rand_int(random_seed, idx,
                                           NODE_SUBGRAPH_STREAM + d, num_edges);
      else
        color[d] = (idx * num_edges / num_nodes) % num_edges;
    }
""",
    """    if(block_random_colors) {
      block_random_point<N2, N1>(idx, num_nodes, num_edges, color);
      return;
    }
    for (int d = 0; d < N1; d++) {
      if(random_colors)
        color[d] = Philox_2x32<>::rand_int(random_seed, idx,
                                           NODE_SUBGRAPH_STREAM + d, num_edges);
      else
        color[d] = (idx * num_edges / num_nodes) % num_edges;
    }
""",
    1,
)

s = s.replace(
    """    for (int d = 0; d < N2; d++) {
      if(random_colors)
        color[d] = Philox_2x32<>::rand_int(random_seed, idx,
                                           NODE_SUBGRAPH_STREAM + d, num_edges);
      else
        color[d] = (idx * num_edges / num_nodes) % num_edges;
    }
""",
    """    if(block_random_colors) {
      block_random_point<N1, N2>(idx, num_nodes, num_edges, color);
      return;
    }
    for (int d = 0; d < N2; d++) {
      if(random_colors)
        color[d] = Philox_2x32<>::rand_int(random_seed, idx,
                                           NODE_SUBGRAPH_STREAM + d, num_edges);
      else
        color[d] = (idx * num_edges / num_nodes) % num_edges;
    }
""",
    1,
)

s = s.replace(
    """    if(!strcmp(argv[i], "-random")) {
      random_colors = true;
      continue;
    }

    if(!strcmp(argv[i], "-wait")) {
""",
    """    if(!strcmp(argv[i], "-random")) {
      random_colors = true;
      continue;
    }

    if(!strcmp(argv[i], "-block_random")) {
      random_colors = true;
      block_random_colors = true;
      continue;
    }

    if(!strcmp(argv[i], "-block_volume")) {
      block_random_volume = atoi(argv[++i]);
      if(block_random_volume < 1) block_random_volume = 1;
      continue;
    }

    if(!strcmp(argv[i], "-wait")) {
""",
    1,
)

p.write_text(s)

rp = Path(".local/tile_sweep_publication_shard.py")
r = rp.read_text()
r = r.replace(
    '    base.append("-random")',
    '    base.extend(["-block_random", "-block_volume", os.environ.get("REALM_TILE_SWEEP_BLOCK_VOLUME", "1024")])',
)
r = r.replace(
    '"buffer_set": buffer_set,\n        "ops": ops,',
    '"buffer_set": buffer_set,\n        "field_mode": "block_random",\n        "block_volume": int(os.environ.get("REALM_TILE_SWEEP_BLOCK_VOLUME", "1024")),\n        "ops": ops,',
)
r = r.replace(
    '"cmd": base + extra + op_args,',
    '"field_mode": "block_random",\n                                "block_volume": int(os.environ.get("REALM_TILE_SWEEP_BLOCK_VOLUME", "1024")),\n                                "cmd": base + extra + op_args,',
)
r = r.replace(
    '"timing_source": task["timing_source"],\n                "rc": "timeout",',
    '"timing_source": task["timing_source"],\n                "field_mode": task.get("field_mode"),\n                "block_volume": task.get("block_volume"),\n                "rc": "timeout",',
)
r = r.replace(
    '"timing_source": task["timing_source"],\n            "selected_field": task["selected_field"],',
    '"timing_source": task["timing_source"],\n            "selected_field": task["selected_field"],\n            "field_mode": task.get("field_mode"),\n            "block_volume": task.get("block_volume"),',
)
r = r.replace(
    '"timing_source": task["timing_source"],\n                "rc": rc,',
    '"timing_source": task["timing_source"],\n                "field_mode": task.get("field_mode"),\n                "block_volume": task.get("block_volume"),\n                "rc": rc,',
)
r = r.replace(
    '"timing_source": task["timing_source"],\n            "selected_field": task["selected_field"],',
    '"timing_source": task["timing_source"],\n            "selected_field": task["selected_field"],\n            "field_mode": task.get("field_mode"),\n            "block_volume": task.get("block_volume"),',
    1,
)
rp.write_text(r)
