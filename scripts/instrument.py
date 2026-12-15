"""Add score export to the pinned CLI without changing its training logic."""

from pathlib import Path

path = Path("src/FedTree/fedtree_train.cpp")
source = path.read_text()
anchor = 'LOG(INFO)<<"end horizontal training";'
assert source.count(anchor) == 1
if "scores.txt" not in source:
    path.write_text(
        "#include <fstream>\n"
        + source.replace(
            anchor,
            anchor
            + """
        std::ofstream out("scores.txt");
        out.precision(10);
        SyncArray<float_type> margins;
        parties[0].gbdt.predict_raw(fl_param.gbdt_param,test_dataset,margins);
        for(int i=0;i<margins.size();++i)
            out << 1.0/(1.0+std::exp(-margins.host_data()[i])) << std::endl;
        out.close();
        std::cout << "actual_trees=" << server.global_trees.trees.size() << std::endl;
    """,
        )
    )
trainer = Path("src/FedTree/FL/FLtrainer.cpp")
s = trainer.read_text()
if "hist_bytes=" not in s:
    for anchor, output in [
        (
            "aggregator.booster.fbuilder->append_hist(hist, missing_gh, n_partition, n_splits, j);",
            'std::cout << "hist_bytes=" << (hist.size()+missing_gh.size())*2*sizeof(float_type) << std::endl;',
        ),
        (
            "trees_this_round[k] = server.booster.fbuilder->get_tree();",
            'std::cout << "node_bytes=" << trees_this_round[k].nodes.size()*sizeof(Tree::TreeNode)*n_parties << std::endl;',
        ),
    ]:
        assert anchor in s
        s = s.replace(anchor, anchor + "\n" + output, 1)
    trainer.write_text(s)
# Clang traps on deletion via an abstract base without a virtual destructor.
metric = Path("include/FedTree/metric/metric.h")
s = metric.read_text()
if "~Metric" not in s:
    metric.write_text(
        s.replace("public:", "public:\n    virtual ~Metric() = default;", 1)
    )
