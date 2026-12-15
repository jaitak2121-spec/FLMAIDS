// Local adapter for the pinned FedTree library. Use only same-build local files.
#include <fstream>
#include "FedTree/parser.h"
#include "FedTree/Tree/gbdt.h"

int main(int argc, char **argv) {
    FLParam opts;
    Parser parser;
    parser.parse_param(opts, argc, argv);
    auto &param = opts.gbdt_param;
    DataSet data;
    data.load_from_file(param.path, opts);
    GBDT ensemble;
    parser.load_model(param.model_path, param, ensemble.trees);
    std::ofstream out("predictions.txt");
    out.precision(10);
    // Emit validation checkpoints in descending order. No model refits.
    bool curve = std::getenv("DAILY_CURVE") != nullptr;
    while (!ensemble.trees.empty()) {
        SyncArray<float_type> margins;
        ensemble.predict_raw(param, data, margins);
        for (int i=0; i<margins.size(); ++i)
            out << 1.0/(1.0+std::exp(-margins.host_data()[i])) << '\n';
        if (!curve) break;
        ensemble.trees.pop_back();
    }
    return out.good() ? 0 : 1;
}
