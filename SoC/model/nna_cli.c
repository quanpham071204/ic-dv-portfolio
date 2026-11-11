#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include "nna_ref.h"

static int read_cfg_file(const char *path, nna_cfg_t *cfg)
{
    FILE *fp = fopen(path, "r");
    uint32_t vals[12];
    int count = 0;
    char tok[128];

    if (fp == NULL) {
        return -1;
    }

    while (count < 12 && fscanf(fp, "%127s", tok) == 1) {
        char *endptr = NULL;
        unsigned long parsed;

        if (tok[0] == '#') {
            int ch = fgetc(fp);
            while (ch != EOF && ch != '\n') {
                ch = fgetc(fp);
            }
            continue;
        }
        if (tok[0] == '-') {
            fclose(fp);
            return -1;
        }

        errno = 0;
        parsed = strtoul(tok, &endptr, 0);
        if (errno != 0 || endptr == tok || *endptr != '\0' || parsed > 0xFFFFFFFFul) {
            fclose(fp);
            return -1;
        }
        vals[count++] = (uint32_t)parsed;
    }

    fclose(fp);
    if (count != 12) {
        return -1;
    }

    cfg->src_addr  = vals[0];
    cfg->wgt_addr  = vals[1];
    cfg->bias_addr = vals[2];
    cfg->dst_addr  = vals[3];
    cfg->height    = vals[4];
    cfg->width     = vals[5];
    cfg->cin       = vals[6];
    cfg->cout      = vals[7];
    cfg->kernel    = vals[8];
    cfg->shift     = vals[9];
    cfg->relu      = vals[10];
    cfg->pool      = vals[11];
    return 0;
}

int main(int argc, char **argv)
{
    nna_cfg_t cfg;
    uint8_t tensor_ram[NNA_TENSOR_BYTES];
    FILE *fin;
    FILE *fout;
    int illegal;

    if (argc != 4) {
        fprintf(stderr, "Usage: %s <cfg.txt> <mem_in.bin> <mem_out.bin>\n", argv[0]);
        return 2;
    }

    if (read_cfg_file(argv[1], &cfg) != 0) {
        fprintf(stderr, "Error reading config file: %s\n", argv[1]);
        return 2;
    }

    fin = fopen(argv[2], "rb");
    if (fin == NULL) {
        fprintf(stderr, "Error opening input memory file: %s\n", argv[2]);
        return 2;
    }
    if (fread(tensor_ram, 1u, NNA_TENSOR_BYTES, fin) != NNA_TENSOR_BYTES) {
        fprintf(stderr, "Error reading %u bytes from: %s\n", NNA_TENSOR_BYTES, argv[2]);
        fclose(fin);
        return 2;
    }
    fclose(fin);

    illegal = nna_run(&cfg, tensor_ram);

    fout = fopen(argv[3], "wb");
    if (fout == NULL) {
        fprintf(stderr, "Error opening output memory file: %s\n", argv[3]);
        return 2;
    }
    if (fwrite(tensor_ram, 1u, NNA_TENSOR_BYTES, fout) != NNA_TENSOR_BYTES) {
        fprintf(stderr, "Error writing %u bytes to: %s\n", NNA_TENSOR_BYTES, argv[3]);
        fclose(fout);
        return 2;
    }
    if (fclose(fout) != 0) {
        return 2;
    }

    printf("illegal=%d\n", illegal);
    return 0;
}
