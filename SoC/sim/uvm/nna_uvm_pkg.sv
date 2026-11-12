`timescale 1ns/1ps
`include "uvm_macros.svh"

package nna_uvm_pkg;
    import uvm_pkg::*;

    localparam int unsigned RAM_BASE = 32'h1000_0000;
    localparam int unsigned RAM_SIZE = 65536;

    import "DPI-C" function int nna_dpi_run(
        input int unsigned cfg12 [0:11],
        inout byte unsigned mem [0:65535]
    );

    import "DPI-C" function void nna_dpi_out_dims(
        input int unsigned cfg12 [0:11],
        output int hout,
        output int wout
    );

    function automatic int unsigned register_mask(input bit [11:0] addr);
        case (addr)
            12'h000: return 32'h0000_0004;
            12'h004: return 32'h0000_0007;
            12'h008, 12'h00c, 12'h010, 12'h014:
                return 32'hffff_ffff;
            12'h018: return 32'h0000_3f3f;
            12'h01c: return 32'h003f_03ff;
            12'h020: return 32'h0003_1f03;
            12'h024: return 32'hffff_ffff;
            default: return 0;
        endcase
    endfunction

    class tensor_mem extends uvm_object;
        `uvm_object_utils(tensor_mem)

        byte unsigned bytes [0:65535];
        int unsigned max_wait = 3;

        function new(string name = "tensor_mem");
            super.new(name);
            foreach (bytes[i])
                bytes[i] = 8'ha5;
        endfunction

        function int unsigned index_of(input int unsigned addr);
            return (addr - RAM_BASE) & 32'h0000_ffff;
        endfunction

        function logic [31:0] read_word(input int unsigned addr);
            logic [31:0] value;
            int unsigned index;
            index = index_of(addr);
            for (int lane = 0; lane < 4; lane++)
                value[8*lane +: 8] = bytes[(index + lane) & 16'hffff];
            return value;
        endfunction

        function void write_word(
            input int unsigned addr,
            input logic [31:0] value,
            input logic [3:0] strobes
        );
            int unsigned index;
            index = index_of(addr);
            for (int lane = 0; lane < 4; lane++)
                if (strobes[lane])
                    bytes[(index + lane) & 16'hffff] =
                        value[8*lane +: 8];
        endfunction
    endclass

    class layer_cfg extends uvm_object;
        `uvm_object_utils(layer_cfg)

        int unsigned src_addr;
        int unsigned wgt_addr;
        int unsigned bias_addr;
        int unsigned dst_addr;
        rand int unsigned height;
        rand int unsigned width;
        rand int unsigned cin;
        rand int unsigned cout;
        rand int unsigned kernel;
        rand int unsigned shift;
        rand bit relu;
        rand bit pool;
        rand int unsigned max_wait;

        constraint simple_legal {
            height inside {[1:12]};
            width inside {[1:12]};
            cin inside {[1:24]};
            cout inside {[1:8]};
            kernel inside {[0:2]};
            shift inside {[0:6]};
            max_wait inside {[0:3]};
        }

        function new(string name = "layer_cfg");
            super.new(name);
        endfunction

        function int unsigned kh();
            return kernel == 1 ? 3 : 1;
        endfunction

        function int unsigned kw();
            return kernel == 0 ? 1 : 3;
        endfunction

        function void post_randomize();
            int unsigned min_h;
            int unsigned min_w;
            min_h = kh() + (pool ? 1 : 0);
            min_w = kw() + (pool ? 1 : 0);
            if (height < min_h)
                height = min_h;
            if (width < min_w)
                width = min_w;
        endfunction

        function void to_words(output int unsigned words [0:11]);
            words[0] = src_addr;
            words[1] = wgt_addr;
            words[2] = bias_addr;
            words[3] = dst_addr;
            words[4] = height;
            words[5] = width;
            words[6] = cin;
            words[7] = cout;
            words[8] = kernel;
            words[9] = shift;
            words[10] = relu;
            words[11] = pool;
        endfunction

        // Diagnostic coverage classification only. The C model decides legality.
        function bit [11:0] illegal_causes();
            bit [11:0] m;
            int unsigned hkernel;
            int unsigned wkernel;
            hkernel = kernel == 1 ? 3 : 1;
            wkernel = kernel == 0 ? 1 : 3;
            m = '0;
            m[0] = height == 0 || width == 0;
            m[1] = height > 32 || width > 32;
            m[2] = kernel < 3 &&
                   (height < hkernel || width < wkernel);
            m[3] = cin == 0;
            m[4] = cin > 512;
            m[5] = cout == 0;
            m[6] = cout > 32;
            m[7] = kernel == 3;
            m[8] = pool && kernel < 3 &&
                   height >= hkernel && width >= wkernel &&
                   ((height - hkernel + 1) < 2 ||
                    (width - wkernel + 1) < 2);
            m[9] = |(src_addr[1:0] | wgt_addr[1:0] |
                     bias_addr[1:0] | dst_addr[1:0]);
            m[10] = src_addr < RAM_BASE || wgt_addr < RAM_BASE ||
                    bias_addr < RAM_BASE || dst_addr < RAM_BASE;
            m[11] = src_addr >= RAM_BASE + RAM_SIZE ||
                    wgt_addr >= RAM_BASE + RAM_SIZE ||
                    bias_addr >= RAM_BASE + RAM_SIZE ||
                    dst_addr >= RAM_BASE + RAM_SIZE;
            return m;
        endfunction

        function void place_and_fill(tensor_mem ram, int style = -1);
            int unsigned words [0:11];
            int sizes [0:3];
            int order [0:3];
            int offsets [0:3];
            int hout;
            int wout;
            int total;
            int free_words;
            int cursor;
            int gap;
            int pick;
            int temp;
            int index;
            int value;
            bit full_range;
            logic [31:0] bias_value;

            // Obtain dimensions before addresses are assigned.
            src_addr = RAM_BASE;
            wgt_addr = RAM_BASE;
            bias_addr = RAM_BASE;
            dst_addr = RAM_BASE;
            to_words(words);
            nna_dpi_out_dims(words, hout, wout);
            if (hout <= 0 || wout <= 0)
                `uvm_fatal("LAYOUT", "place_and_fill requires a legal shape")

            sizes[0] = height * width * cin;
            sizes[1] = cout * kh() * kw() * cin;
            sizes[2] = 4 * cout;
            sizes[3] = hout * wout * cout;
            total = 0;
            for (int i = 0; i < 4; i++) begin
                sizes[i] = (sizes[i] + 3) & ~3;
                total += sizes[i];
                order[i] = i;
            end
            if (total > RAM_SIZE)
                `uvm_fatal("LAYOUT", "Layer regions do not fit tensor RAM")

            for (int i = 3; i > 0; i--) begin
                pick = $urandom_range(i, 0);
                temp = order[i];
                order[i] = order[pick];
                order[pick] = temp;
            end

            // Random permutation plus random gaps guarantees non-overlap.
            free_words = (RAM_SIZE - total) / 4;
            cursor = 0;
            for (int i = 0; i < 4; i++) begin
                gap = $urandom_range(free_words, 0);
                cursor += 4 * gap;
                free_words -= gap;
                offsets[order[i]] = cursor;
                cursor += sizes[order[i]];
            end

            src_addr = RAM_BASE + offsets[0];
            wgt_addr = RAM_BASE + offsets[1];
            bias_addr = RAM_BASE + offsets[2];
            dst_addr = RAM_BASE + offsets[3];
            ram.max_wait = max_wait;

            foreach (ram.bytes[i])
                ram.bytes[i] = $urandom;

            full_range = style == 1 ||
                         (style < 0 && $urandom_range(4, 0) == 0);

            index = offsets[0];
            for (int i = 0; i < height * width * cin; i++) begin
                value = full_range ? int'($urandom_range(255, 0)) :
                                    int'($urandom_range(16, 0)) - 8;
                ram.bytes[index + i] = style == 2 ? 0 : value;
            end

            index = offsets[1];
            for (int i = 0; i < cout * kh() * kw() * cin; i++) begin
                value = full_range ? int'($urandom_range(255, 0)) :
                                    int'($urandom_range(16, 0)) - 8;
                ram.bytes[index + i] = style == 2 ? 0 : value;
            end

            index = offsets[2];
            for (int co = 0; co < cout; co++) begin
                if (style == 2)
                    bias_value = co[0] ? 32'h8000_0000 : 32'h7fff_ffff;
                else if (full_range)
                    bias_value = $urandom;
                else
                    bias_value = int'($urandom_range(64, 0)) - 32;
                for (int lane = 0; lane < 4; lane++)
                    ram.bytes[index + 4*co + lane] =
                        bias_value[8*lane +: 8];
            end
        endfunction
    endclass

    class apb_item extends uvm_sequence_item;
        `uvm_object_utils(apb_item)

        rand bit [11:0] addr;
        rand logic [31:0] data;
        rand bit write;
        logic [3:0] strb;
        logic [2:0] prot;
        logic busy;
        logic waiting;

        function new(string name = "apb_item");
            super.new(name);
        endfunction
    endclass

    class apb_sequencer extends uvm_sequencer #(apb_item);
        `uvm_component_utils(apb_sequencer)
        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction
    endclass

    class apb_driver extends uvm_driver #(apb_item);
        `uvm_component_utils(apb_driver)
        virtual apb_if vif;

        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            if (!uvm_config_db#(virtual apb_if)::get(
                    this, "", "apb_vif", vif))
                `uvm_fatal("NOVIF", "apb_vif not configured")
        endfunction

        task run_phase(uvm_phase phase);
            apb_item req;
            vif.psel = 0;
            vif.penable = 0;
            vif.pwrite = 0;
            vif.paddr = 0;
            vif.pwdata = 0;
            vif.pstrb = 0;
            vif.pprot = 0;
            wait (vif.resetn === 1'b1);
            forever begin
                seq_item_port.get_next_item(req);
                @(negedge vif.clk);
                vif.psel = 1;
                vif.penable = 0;
                vif.paddr = req.addr;
                vif.pwrite = req.write;
                vif.pwdata = req.data;
                vif.pstrb = $urandom_range(15, 0);
                vif.pprot = $urandom_range(7, 0);
                @(negedge vif.clk);
                vif.penable = 1;
                do begin
                    @(posedge vif.clk);
                end while (vif.pready !== 1'b1);
                if (!req.write)
                    req.data = vif.prdata;
                @(negedge vif.clk);
                vif.psel = 0;
                vif.penable = 0;
                seq_item_port.item_done();
            end
        endtask
    endclass

    class apb_monitor extends uvm_monitor;
        `uvm_component_utils(apb_monitor)
        virtual apb_if vif;
        uvm_analysis_port #(apb_item) ap;

        function new(string name, uvm_component parent);
            super.new(name, parent);
            ap = new("ap", this);
        endfunction

        function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            if (!uvm_config_db#(virtual apb_if)::get(
                    this, "", "apb_vif", vif))
                `uvm_fatal("NOVIF", "apb_vif not configured")
        endfunction

        task run_phase(uvm_phase phase);
            apb_item t;
            forever begin
                @(posedge vif.clk);
                if (vif.resetn && vif.psel && vif.penable && vif.pready) begin
                    t = apb_item::type_id::create("completed_apb");
                    t.addr = vif.paddr;
                    t.write = vif.pwrite;
                    t.data = vif.pwrite ? vif.pwdata : vif.prdata;
                    t.strb = vif.pstrb;
                    t.prot = vif.pprot;
                    t.busy = vif.busy;
                    t.waiting = vif.mem_wait;
                    // Capture pre-edge values; publish after DUT NBA updates.
                    #1ps;
                    ap.write(t);
                end
            end
        endtask
    endclass

    class apb_agent extends uvm_agent;
        `uvm_component_utils(apb_agent)
        virtual apb_if vif;
        apb_sequencer sqr;
        apb_driver drv;
        apb_monitor mon;

        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            if (!uvm_config_db#(virtual apb_if)::get(
                    this, "", "apb_vif", vif))
                `uvm_fatal("NOVIF", "apb_vif not configured")
            sqr = apb_sequencer::type_id::create("sqr", this);
            drv = apb_driver::type_id::create("drv", this);
            mon = apb_monitor::type_id::create("mon", this);
        endfunction

        function void connect_phase(uvm_phase phase);
            super.connect_phase(phase);
            drv.seq_item_port.connect(sqr.seq_item_export);
        endfunction
    endclass

    class mem_item extends uvm_sequence_item;
        `uvm_object_utils(mem_item)
        logic [31:0] addr;
        logic [31:0] wdata;
        logic [31:0] rdata;
        logic [3:0] wstrb;
        logic busy;

        function new(string name = "mem_item");
            super.new(name);
        endfunction
    endclass

    class mem_driver extends uvm_component;
        `uvm_component_utils(mem_driver)
        virtual mem_if vif;
        tensor_mem ram;

        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            if (!uvm_config_db#(virtual mem_if)::get(
                    this, "", "mem_vif", vif))
                `uvm_fatal("NOVIF", "mem_vif not configured")
            if (!uvm_config_db#(tensor_mem)::get(this, "", "ram", ram))
                `uvm_fatal("NORAM", "Shared tensor memory not configured")
        endfunction

        task run_phase(uvm_phase phase);
            bit pending;
            int unsigned remaining;
            pending = 0;
            remaining = 0;
            vif.mem_ready = 0;
            vif.mem_rdata = 0;
            forever begin
                @(negedge vif.clk);
                vif.mem_ready = 0;
                vif.mem_rdata = $urandom;

                if (!vif.resetn || !vif.mem_valid) begin
                    // A soft reset may withdraw an uncompleted request.
                    pending = 0;
                end else begin
                    if (!pending) begin
                        remaining = $urandom_range(ram.max_wait, 0);
                        pending = 1;
                    end
                    if (remaining == 0) begin
                        vif.mem_ready = 1;
                        vif.mem_rdata = ram.read_word(vif.mem_addr);
                    end else begin
                        remaining--;
                    end
                end

                @(posedge vif.clk);
                if (vif.resetn && vif.mem_valid && vif.mem_ready) begin
                    ram.write_word(vif.mem_addr, vif.mem_wdata,
                                   vif.mem_wstrb);
                    pending = 0;
                end
            end
        endtask
    endclass

    class mem_monitor extends uvm_monitor;
        `uvm_component_utils(mem_monitor)
        virtual mem_if vif;
        uvm_analysis_port #(mem_item) ap;

        function new(string name, uvm_component parent);
            super.new(name, parent);
            ap = new("ap", this);
        endfunction

        function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            if (!uvm_config_db#(virtual mem_if)::get(
                    this, "", "mem_vif", vif))
                `uvm_fatal("NOVIF", "mem_vif not configured")
        endfunction

        task run_phase(uvm_phase phase);
            mem_item t;
            forever begin
                @(posedge vif.clk);
                if (vif.resetn && vif.mem_valid && vif.mem_ready) begin
                    t = mem_item::type_id::create("completed_mem");
                    t.addr = vif.mem_addr;
                    t.wdata = vif.mem_wdata;
                    t.rdata = vif.mem_rdata;
                    t.wstrb = vif.mem_wstrb;
                    t.busy = vif.busy;
                    #1ps;
                    ap.write(t);
                end
            end
        endtask
    endclass

    class mem_agent extends uvm_agent;
        `uvm_component_utils(mem_agent)
        tensor_mem ram;
        mem_driver drv;
        mem_monitor mon;

        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        function void build_phase(uvm_phase phase);
            int configured_wait;
            super.build_phase(phase);
            if (!uvm_config_db#(tensor_mem)::get(this, "", "ram", ram))
                `uvm_fatal("NORAM", "Shared tensor memory not configured")
            if (uvm_config_db#(int)::get(
                    this, "", "max_wait", configured_wait)) begin
                if (configured_wait < 0)
                    `uvm_fatal("WAIT", "max_wait must be nonnegative")
                ram.max_wait = configured_wait;
            end
            drv = mem_driver::type_id::create("drv", this);
            mon = mem_monitor::type_id::create("mon", this);
        endfunction
    endclass

    typedef enum int {
        EV_START,
        EV_END,
        EV_RESET_BUSY_WAIT,
        EV_RESET_BUSY_NOWAIT,
        EV_RESET_IDLE,
        EV_START_BUSY,
        EV_CFG_BUSY,
        EV_BACK_TO_BACK
    } nna_event_kind;

    class nna_event extends uvm_object;
        `uvm_object_utils(nna_event)
        nna_event_kind kind;
        layer_cfg cfg;
        bit illegal;
        bit [11:0] causes;
        bit pos_sat;
        bit neg_sat;
        bit negative;

        function new(string name = "nna_event");
            super.new(name);
        endfunction
    endclass

    `uvm_analysis_imp_decl(_apb)
    `uvm_analysis_imp_decl(_mem)

    class nna_scoreboard extends uvm_scoreboard;
        `uvm_component_utils(nna_scoreboard)

        virtual apb_if vif;
        tensor_mem ram;
        uvm_analysis_imp_apb #(apb_item, nna_scoreboard) apb_imp;
        uvm_analysis_imp_mem #(mem_item, nna_scoreboard) mem_imp;
        uvm_analysis_port #(nna_event) events;

        int unsigned shadow [0:9];
        byte unsigned expected [0:65535];
        layer_cfg run_cfg;
        bit active;
        bit current_illegal;
        bit done;
        bit error_flag;
        bit irq_en;
        int unsigned busy_cycles;
        int unsigned last_cycles;
        longint unsigned tick;
        longint unsigned last_done_tick;
        longint unsigned abort_until;
        bit have_last_done;

        int unsigned checked_layers;
        int unsigned mismatches;
        int unsigned completed_transfers;
        int unsigned reset_busy_wait_count;
        int unsigned reset_busy_nowait_count;
        int unsigned back_to_back_count;

        function new(string name, uvm_component parent);
            super.new(name, parent);
            apb_imp = new("apb_imp", this);
            mem_imp = new("mem_imp", this);
            events = new("events", this);
            reset_state();
        endfunction

        function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            if (!uvm_config_db#(virtual apb_if)::get(
                    this, "", "apb_vif", vif))
                `uvm_fatal("NOVIF", "apb_vif not configured")
            if (!uvm_config_db#(tensor_mem)::get(this, "", "ram", ram))
                `uvm_fatal("NORAM", "Shared tensor memory not configured")
        endfunction

        function void reset_state();
            foreach (shadow[i])
                shadow[i] = 0;
            active = 0;
            current_illegal = 0;
            done = 0;
            error_flag = 0;
            irq_en = 0;
            busy_cycles = 0;
            last_cycles = 0;
            tick = 0;
            last_done_tick = 0;
            abort_until = 0;
            have_last_done = 0;
        endfunction

        function void fail(string message);
            mismatches++;
            `uvm_error("NNA_CHECK", message)
        endfunction

        function layer_cfg shadow_configuration();
            layer_cfg c;
            c = layer_cfg::type_id::create("accepted_configuration");
            c.src_addr = shadow[2];
            c.wgt_addr = shadow[3];
            c.bias_addr = shadow[4];
            c.dst_addr = shadow[5];
            c.width = shadow[6][5:0];
            c.height = shadow[6][13:8];
            c.cin = shadow[7][9:0];
            c.cout = shadow[7][21:16];
            c.kernel = shadow[8][1:0];
            c.shift = shadow[8][12:8];
            c.relu = shadow[8][16];
            c.pool = shadow[8][17];
            c.max_wait = ram.max_wait;
            return c;
        endfunction

        function void emit_activity(nna_event_kind kind);
            nna_event e;
            e = nna_event::type_id::create("activity");
            e.kind = kind;
            events.write(e);
        endfunction

        function void compare_memory();
            int unsigned bad;
            int first_bad;
            bad = 0;
            first_bad = -1;
            foreach (expected[i]) begin
                if (ram.bytes[i] !== expected[i]) begin
                    bad++;
                    if (first_bad < 0)
                        first_bad = i;
                end
            end
            if (bad != 0) begin
                mismatches += bad;
                `uvm_error("NNA_MEMORY", $sformatf(
                    "%0d byte mismatches; first address=%08x expected=%02x actual=%02x",
                    bad, RAM_BASE + first_bad, expected[first_bad],
                    ram.bytes[first_bad]))
            end
        endfunction

        function void finish_run();
            nna_event e;
            int unsigned words [0:11];
            int hout;
            int wout;
            int index;
            int count;
            active = 0;
            done = 1;
            error_flag = current_illegal;
            last_cycles = current_illegal ? 0 : busy_cycles;
            compare_memory();
            checked_layers++;
            last_done_tick = tick;
            have_last_done = 1;

            e = nna_event::type_id::create("run_end");
            e.kind = EV_END;
            e.cfg = run_cfg;
            e.illegal = current_illegal;
            e.causes = run_cfg.illegal_causes();
            if (!current_illegal) begin
                run_cfg.to_words(words);
                nna_dpi_out_dims(words, hout, wout);
                index = run_cfg.dst_addr - RAM_BASE;
                count = hout * wout * run_cfg.cout;
                for (int i = 0; i < count; i++) begin
                    if (expected[index + i] == 8'h7f)
                        e.pos_sat = 1;
                    if (expected[index + i] == 8'h80)
                        e.neg_sat = 1;
                    if (!run_cfg.relu && $signed(expected[index + i]) < 0)
                        e.negative = 1;
                end
            end
            events.write(e);
        endfunction

        function void accept_start();
            int unsigned words [0:11];
            nna_event e;
            if (active)
                fail("Accepted a new start before the previous run ended");

            run_cfg = shadow_configuration();
            run_cfg.to_words(words);
            foreach (expected[i])
                expected[i] = ram.bytes[i];

            current_illegal = nna_dpi_run(words, expected) != 0;
            busy_cycles = 0;
            done = 0;
            error_flag = 0;
            active = !current_illegal;

            e = nna_event::type_id::create("run_start");
            e.kind = EV_START;
            e.cfg = run_cfg;
            e.illegal = current_illegal;
            e.causes = run_cfg.illegal_causes();
            events.write(e);

            if (have_last_done && tick - last_done_tick <= 4) begin
                back_to_back_count++;
                emit_activity(EV_BACK_TO_BACK);
            end
            if (current_illegal)
                finish_run();
        endfunction

        function void write_apb(apb_item t);
            logic [31:0] want;
            int index;
            if (!t.write) begin
                want = 0;
                case (t.addr)
                    12'h000: want = irq_en ? 32'h4 : 0;
                    12'h004: begin
                        want[0] = t.busy;
                        want[1] = done;
                        want[2] = error_flag;
                    end
                    12'h008, 12'h00c, 12'h010, 12'h014,
                    12'h018, 12'h01c, 12'h020:
                        want = shadow[t.addr >> 2];
                    12'h024: want = last_cycles;
                    default: want = 0;
                endcase
                if (t.data !== want)
                    fail($sformatf(
                        "Read offset=%03x expected=%08x actual=%08x",
                        t.addr, want, t.data));
                return;
            end

            case (t.addr)
                12'h000: begin
                    if (t.data[1]) begin
                        if (t.busy) begin
                            if (t.waiting) begin
                                reset_busy_wait_count++;
                                emit_activity(EV_RESET_BUSY_WAIT);
                            end else begin
                                reset_busy_nowait_count++;
                                emit_activity(EV_RESET_BUSY_NOWAIT);
                            end
                        end else begin
                            emit_activity(EV_RESET_IDLE);
                        end
                        // Do not compare the partially written aborted image.
                        active = 0;
                        done = 0;
                        error_flag = 0;
                        abort_until = tick + 4;
                    end else begin
                        irq_en = t.data[2];
                        if (t.data[0]) begin
                            if (t.busy)
                                emit_activity(EV_START_BUSY);
                            else
                                accept_start();
                        end
                    end
                end
                12'h004: begin
                    if (t.data[1])
                        done = 0;
                    if (t.data[2])
                        error_flag = 0;
                end
                12'h008, 12'h00c, 12'h010, 12'h014,
                12'h018, 12'h01c, 12'h020: begin
                    if (t.busy) begin
                        emit_activity(EV_CFG_BUSY);
                    end else begin
                        index = t.addr >> 2;
                        shadow[index] = t.data & register_mask(t.addr);
                    end
                end
                default: begin end
            endcase
        endfunction

        function void write_mem(mem_item t);
            completed_transfers++;
            if (t.busy !== 1'b1)
                fail("Memory transfer completed while busy was not asserted");
            if (!active && tick > abort_until)
                fail("Memory transfer outside a legal, non-aborted run");
        endfunction

        task run_phase(uvm_phase phase);
            logic pre_busy;
            forever begin
                @(posedge vif.clk);
                pre_busy = vif.busy;
                if (vif.resetn)
                    tick++;
                // APB callbacks run at +1 ps; RAM writes occur at the edge.
                #2ps;
                if (!vif.resetn) begin
                    reset_state();
                end else begin
                    if (active) begin
                        if (pre_busy === 1'b1)
                            busy_cycles++;
                        if (vif.busy === 1'b0) begin
                            if (busy_cycles == 0)
                                fail("Legal start did not raise busy");
                            finish_run();
                        end
                    end
                    if (!active && vif.busy === 1'b1 && tick > abort_until)
                        fail("Busy asserted without an active legal run");
                    if (vif.irq !== (done && irq_en))
                        fail($sformatf(
                            "IRQ expected=%0b actual=%0b done=%0b irq_en=%0b",
                            done && irq_en, vif.irq, done, irq_en));
                end
            end
        endtask

        function void check_phase(uvm_phase phase);
            super.check_phase(phase);
            if (active)
                fail("Test ended with an unchecked active run");
        endfunction

        function void report_phase(uvm_phase phase);
            super.report_phase(phase);
            `uvm_info("NNA_SCOREBOARD", $sformatf(
                "checked_layers=%0d mismatches=%0d completed_mem_transfers=%0d",
                checked_layers, mismatches, completed_transfers), UVM_NONE)
        endfunction
    endclass

    class nna_coverage extends uvm_subscriber #(nna_event);
        `uvm_component_utils(nna_coverage)

        int kernel_value;
        int height_value;
        int width_value;
        int cin_value;
        int cout_value;
        int shift_value;
        int wait_value;
        bit relu_value;
        bit pool_value;
        bit illegal_value;
        int cause_value;
        int activity_value;
        bit positive_saturation;
        bit negative_saturation;
        bit negative_result;

        covergroup start_cg;
            option.per_instance = 1;
            k: coverpoint kernel_value {
                bins k1x1 = {0};
                bins k3x3 = {1};
                bins k1x3 = {2};
            }
            r: coverpoint relu_value {
                bins off = {0};
                bins on = {1};
            }
            p: coverpoint pool_value {
                bins off = {0};
                bins on = {1};
            }
            // Gating excludes illegal pooling configurations from the cross.
            kernel_relu_pool: cross k, r, p iff (!illegal_value);

            h: coverpoint height_value {
                bins one = {1};
                bins two = {2};
                bins three = {3};
                bins low_range = {[4:15]};
                bins high_range = {[16:31]};
                bins maximum = {32};
            }
            w: coverpoint width_value {
                bins one = {1};
                bins two = {2};
                bins three = {3};
                bins low_range = {[4:15]};
                bins high_range = {[16:31]};
                bins maximum = {32};
            }
            ci: coverpoint cin_value {
                bins one = {1};
                bins low_range = {[2:15]};
                bins mid_range = {[16:255]};
                bins high_range = {[256:511]};
                bins maximum = {512};
            }
            co: coverpoint cout_value {
                bins one = {1};
                bins low_range = {[2:15]};
                bins high_range = {[16:31]};
                bins maximum = {32};
            }
            sh: coverpoint shift_value {
                bins zero = {0};
                bins one = {1};
                bins low_range = {[2:15]};
                bins high_range = {[16:30]};
                bins maximum = {31};
            }
            waits: coverpoint wait_value {
                bins zero = {0};
                bins one = {1};
                bins multiple = {[2:3]};
            }
        endgroup

        covergroup end_cg;
            option.per_instance = 1;
            result: coverpoint cause_value {
                bins legal_done = {0};
                bins dimension_zero = {1};
                bins dimension_above_32 = {2};
                bins smaller_than_kernel = {3};
                bins cin_zero = {4};
                bins cin_above_512 = {5};
                bins cout_zero = {6};
                bins cout_above_32 = {7};
                bins kernel_3 = {8};
                bins pool_too_small = {9};
                bins address_unaligned = {10};
                bins address_below_base = {11};
                bins address_at_or_after_end = {12};
            }
            sat_positive: coverpoint positive_saturation
                iff (cause_value == 0) {
                bins seen = {1};
            }
            sat_negative: coverpoint negative_saturation
                iff (cause_value == 0) {
                bins seen = {1};
            }
            negative_relu_off: coverpoint negative_result
                iff (cause_value == 0) {
                bins seen = {1};
            }
        endgroup

        covergroup activity_cg;
            option.per_instance = 1;
            activity: coverpoint activity_value {
                bins reset_busy_waiting = {EV_RESET_BUSY_WAIT};
                bins reset_busy_not_waiting = {EV_RESET_BUSY_NOWAIT};
                bins reset_idle = {EV_RESET_IDLE};
                bins start_busy = {EV_START_BUSY};
                bins config_busy = {EV_CFG_BUSY};
                bins back_to_back = {EV_BACK_TO_BACK};
            }
        endgroup

        function new(string name, uvm_component parent);
            super.new(name, parent);
            start_cg = new;
            end_cg = new;
            activity_cg = new;
        endfunction

        function void write(nna_event t);
            if (t.kind == EV_START) begin
                kernel_value = t.cfg.kernel;
                height_value = t.cfg.height;
                width_value = t.cfg.width;
                cin_value = t.cfg.cin;
                cout_value = t.cfg.cout;
                shift_value = t.cfg.shift;
                wait_value = t.cfg.max_wait;
                relu_value = t.cfg.relu;
                pool_value = t.cfg.pool;
                illegal_value = t.illegal;
                start_cg.sample();
            end else if (t.kind == EV_END) begin
                positive_saturation = t.pos_sat;
                negative_saturation = t.neg_sat;
                negative_result = t.negative;
                if (!t.illegal) begin
                    cause_value = 0;
                    end_cg.sample();
                end else begin
                    // One malformed configuration may exercise several causes.
                    for (int i = 0; i < 12; i++) begin
                        if (t.causes[i]) begin
                            cause_value = i + 1;
                            end_cg.sample();
                        end
                    end
                end
            end else begin
                activity_value = t.kind;
                activity_cg.sample();
            end
        endfunction

        function void report_phase(uvm_phase phase);
            super.report_phase(phase);
            `uvm_info("NNA_COVERAGE", $sformatf(
                "start=%0.2f%% end=%0.2f%% activity=%0.2f%%",
                start_cg.get_inst_coverage(),
                end_cg.get_inst_coverage(),
                activity_cg.get_inst_coverage()), UVM_NONE)
        endfunction
    endclass

    class nna_env extends uvm_env;
        `uvm_component_utils(nna_env)
        tensor_mem ram;
        apb_agent apb;
        mem_agent mem;
        nna_scoreboard sb;
        nna_coverage cov;

        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            ram = tensor_mem::type_id::create("ram");
            // Also accessible to sequences using a null context and full path.
            uvm_config_db#(tensor_mem)::set(this, "", "ram", ram);
            uvm_config_db#(tensor_mem)::set(this, "*", "ram", ram);
            apb = apb_agent::type_id::create("apb", this);
            mem = mem_agent::type_id::create("mem", this);
            sb = nna_scoreboard::type_id::create("sb", this);
            cov = nna_coverage::type_id::create("cov", this);
        endfunction

        function void connect_phase(uvm_phase phase);
            super.connect_phase(phase);
            apb.mon.ap.connect(sb.apb_imp);
            mem.mon.ap.connect(sb.mem_imp);
            sb.events.connect(cov.analysis_export);
        endfunction
    endclass

    class apb_access_seq extends uvm_sequence #(apb_item);
        `uvm_object_utils(apb_access_seq)
        bit [11:0] addr;
        logic [31:0] data;
        bit write;

        function new(string name = "apb_access_seq");
            super.new(name);
        endfunction

        task body();
            apb_item req;
            req = apb_item::type_id::create("req");
            start_item(req);
            req.addr = addr;
            req.data = data;
            req.write = write;
            finish_item(req);
            data = req.data;
        endtask
    endclass

    class nna_base_test extends uvm_test;
        `uvm_component_utils(nna_base_test)
        nna_env env;
        int max_run_cycles = 10000000;

        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        function void build_phase(uvm_phase phase);
            super.build_phase(phase);
            env = nna_env::type_id::create("env", this);
            void'($value$plusargs("MAX_RUN_CYCLES=%d", max_run_cycles));
            if (max_run_cycles <= 0)
                `uvm_fatal("TIMEOUT", "MAX_RUN_CYCLES must be positive")
        endfunction

        task wr(bit [11:0] addr, logic [31:0] data);
            apb_access_seq s;
            s = apb_access_seq::type_id::create("write_seq");
            s.addr = addr;
            s.data = data;
            s.write = 1;
            s.start(env.apb.sqr);
        endtask

        task rd(bit [11:0] addr, output logic [31:0] data);
            apb_access_seq s;
            s = apb_access_seq::type_id::create("read_seq");
            s.addr = addr;
            s.data = 0;
            s.write = 0;
            s.start(env.apb.sqr);
            data = s.data;
        endtask

        function layer_cfg new_cfg(
            int unsigned h,
            int unsigned w,
            int unsigned ci,
            int unsigned co,
            int unsigned k = 0,
            int unsigned sh = 2,
            bit r = 0,
            bit p = 0,
            int unsigned waits = 0
        );
            layer_cfg c;
            c = layer_cfg::type_id::create("layer");
            c.height = h;
            c.width = w;
            c.cin = ci;
            c.cout = co;
            c.kernel = k;
            c.shift = sh;
            c.relu = r;
            c.pool = p;
            c.max_wait = waits;
            return c;
        endfunction

        task program_cfg(layer_cfg c);
            env.ram.max_wait = c.max_wait;
            wr(12'h008, c.src_addr);
            wr(12'h00c, c.wgt_addr);
            wr(12'h010, c.bias_addr);
            wr(12'h014, c.dst_addr);
            wr(12'h018, ((c.height & 63) << 8) | (c.width & 63));
            wr(12'h01c, ((c.cout & 63) << 16) | (c.cin & 1023));
            wr(12'h020, (c.kernel & 3) | ((c.shift & 31) << 8) |
                       (int'(c.relu) << 16) | (int'(c.pool) << 17));
        endtask

        task wait_end();
            for (int i = 0; i < max_run_cycles; i++) begin
                @(negedge env.apb.vif.clk);
                if (env.apb.vif.busy === 1'b0)
                    return;
            end
            `uvm_fatal("RUN_TIMEOUT", "Engine did not return to idle")
        endtask

        task read_results();
            logic [31:0] value;
            rd(12'h004, value);
            rd(12'h024, value);
            rd(12'h000, value);
        endtask

        task run_layer(
            layer_cfg c,
            bit load = 1,
            bit enable_irq = 0,
            int style = -1
        );
            if (env.apb.vif.busy !== 1'b0)
                `uvm_fatal("LOAD_BUSY", "Attempt to prepare a layer while busy")
            if (load)
                c.place_and_fill(env.ram, style);
            program_cfg(c);
            wr(12'h000, enable_irq ? 32'h5 : 32'h1);
            wait_end();
            read_results();
        endtask

        function void make_illegal(layer_cfg c, int cause);
            // Start from a shape that isolates each requested boundary.
            c.height = 5;
            c.width = 5;
            c.cin = 2;
            c.cout = 2;
            c.kernel = 0;
            c.pool = 0;
            case (cause)
                1: c.height = 0;
                2: c.height = 33;
                3: begin c.kernel = 1; c.height = 2; end
                4: c.cin = 0;
                5: c.cin = 513;
                6: c.cout = 0;
                7: c.cout = 33;
                8: c.kernel = 3;
                9: begin c.pool = 1; c.height = 1; end
                10: c.src_addr |= 1;
                11: c.wgt_addr = RAM_BASE - 4;
                12: c.bias_addr = RAM_BASE + RAM_SIZE;
                default: `uvm_fatal("CAUSE", "Unknown illegal cause")
            endcase
        endfunction

        task run_illegal(int cause);
            layer_cfg c;
            c = new_cfg(5, 5, 2, 2, 0, 2, 0, 0, cause % 4);
            c.place_and_fill(env.ram);
            make_illegal(c, cause);
            run_layer(c, 0);
        endtask

        virtual task test_body();
            `uvm_fatal("BASE_TEST", "Select a concrete NNA test")
        endtask

        task run_phase(uvm_phase phase);
            phase.raise_objection(this);
            wait (env.apb.vif.resetn === 1'b1);
            @(negedge env.apb.vif.clk);
            test_body();
            repeat (3) @(negedge env.apb.vif.clk);
            phase.drop_objection(this);
        endtask

        function void final_phase(uvm_phase phase);
            uvm_report_server server;
            super.final_phase(phase);
            server = uvm_report_server::get_server();
            $display(
                "NNA_RESULT test=%s layers=%0d mismatches=%0d uvm_errors=%0d",
                get_type_name(), env.sb.checked_layers, env.sb.mismatches,
                server.get_severity_count(UVM_ERROR));
        endfunction
    endclass

    class nna_reg_test extends nna_base_test;
        `uvm_component_utils(nna_reg_test)
        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        task test_body();
            logic [31:0] value;
            bit [11:0] addr;
            for (int i = 0; i <= 9; i++)
                rd(12'(4*i), value);

            for (int i = 2; i <= 8; i++) begin
                addr = 12'(4*i);
                wr(addr, 32'hffff_ffff);
                rd(addr, value);
                wr(addr, 32'ha55a_c33c);
                rd(addr, value);
                wr(addr, 0);
                rd(addr, value);
            end

            wr(12'h024, 32'hffff_ffff);
            rd(12'h024, value);
            wr(12'h004, 32'hffff_ffff);
            rd(12'h004, value);
            wr(12'h000, 32'hffff_ffff);
            read_results();
            wr(12'h000, 32'h4);
            rd(12'h000, value);
            wr(12'h000, 32'hffff_fff8);
            rd(12'h000, value);
            wr(12'h000, 0);

            wr(12'h028, 32'hdead_beef);
            rd(12'h028, value);
            wr(12'h02c, 32'hffff_ffff);
            rd(12'h02c, value);
            wr(12'h3fc, 32'h1234_5678);
            rd(12'h3fc, value);
            wr(12'hffc, 32'hffff_ffff);
            rd(12'hffc, value);
            for (int i = 0; i <= 9; i++)
                rd(12'(4*i), value);
        endtask
    endclass

    class nna_directed_test extends nna_base_test;
        `uvm_component_utils(nna_directed_test)
        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        task test_body();
            layer_cfg c;
            for (int k = 0; k < 3; k++) begin
                for (int r = 0; r < 2; r++) begin
                    for (int p = 0; p < 2; p++) begin
                        c = new_cfg(5, 7, 3, 3, k, 3, r, p,
                                    (k + r + p) % 4);
                        run_layer(c);
                    end
                end
            end

            c = new_cfg(1, 1, 400, 10, 0, 6);
            run_layer(c);
            c = new_cfg(32, 32, 1, 1, 0, 2, 0, 0, 1);
            run_layer(c);
            c = new_cfg(1, 1, 512, 1, 0, 6, 0, 0, 2);
            run_layer(c);
            c = new_cfg(2, 3, 1, 32, 0, 1, 0, 0, 3);
            run_layer(c);

            c = new_cfg(3, 3, 2, 2, 0, 0);
            run_layer(c, 1, 0, 0);
            c = new_cfg(3, 3, 2, 2, 0, 1);
            run_layer(c, 1, 0, 0);
            c = new_cfg(3, 3, 2, 2, 0, 31);
            run_layer(c, 1, 0, 1);

            // Deterministic positive and negative saturation, with ReLU off.
            c = new_cfg(1, 1, 1, 2, 0, 0);
            run_layer(c, 1, 0, 2);
        endtask
    endclass

    class nna_random_test extends nna_base_test;
        `uvm_component_utils(nna_random_test)
        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        task test_body();
            int num_layers;
            layer_cfg c;
            num_layers = 200;
            void'($value$plusargs("NUM_LAYERS=%d", num_layers));
            if (num_layers < 0)
                `uvm_fatal("NUM_LAYERS", "NUM_LAYERS must be nonnegative")
            for (int i = 0; i < num_layers; i++) begin
                c = layer_cfg::type_id::create($sformatf("random_%0d", i));
                if (!c.randomize())
                    `uvm_fatal("RANDOMIZE", "Layer randomization failed")
                c.place_and_fill(env.ram);
                if ($urandom_range(9, 0) == 0)
                    make_illegal(c, $urandom_range(12, 1));
                run_layer(c, 0);
            end
        endtask
    endclass

    class nna_illegal_test extends nna_base_test;
        `uvm_component_utils(nna_illegal_test)
        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        task test_body();
            layer_cfg c;
            for (int cause = 1; cause <= 12; cause++)
                run_illegal(cause);

            // Every field on its own: the coverage bins above merge the two
            // dimensions and the four addresses, so code coverage showed the
            // per-field checks in the RTL were not all exercised.
            for (int f = 0; f < 4; f++) begin
                for (int k = 0; k < 3; k++) begin
                    int unsigned bad;
                    c = new_cfg(5, 5, 2, 2, 0, 2, 0, 0, 0);
                    c.place_and_fill(env.ram);
                    case (f)
                        0: bad = c.src_addr;
                        1: bad = c.wgt_addr;
                        2: bad = c.bias_addr;
                        default: bad = c.dst_addr;
                    endcase
                    case (k)
                        0: bad = bad + 2;              // not a multiple of 4
                        1: bad = 32'h0fff_fffc;        // last word below the RAM
                        default: bad = 32'h1001_0000;  // first word after the RAM
                    endcase
                    case (f)
                        0: c.src_addr = bad;
                        1: c.wgt_addr = bad;
                        2: c.bias_addr = bad;
                        default: c.dst_addr = bad;
                    endcase
                    run_layer(c, 0);
                end
            end
            for (int k = 0; k < 4; k++) begin
                c = new_cfg(5, 5, 2, 2, 0, 2, 0, 0, 0);
                c.place_and_fill(env.ram);
                case (k)
                    0: c.width = 0;
                    1: c.height = 0;
                    2: c.width = 33;
                    default: c.height = 33;
                endcase
                run_layer(c, 0);
            end
        endtask
    endclass

    class nna_busy_test extends nna_base_test;
        `uvm_component_utils(nna_busy_test)
        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        task test_body();
            layer_cfg c;
            logic [31:0] value;
            bit [11:0] addr;

            c = new_cfg(1, 1, 2, 2);
            run_layer(c);

            c = new_cfg(8, 8, 16, 8, 1, 5, 0, 0, 3);
            c.place_and_fill(env.ram);
            program_cfg(c);
            wr(12'h000, 1);

            if (env.apb.vif.busy !== 1'b1)
                env.sb.fail("Busy test layer ended before interference");

            for (int i = 2; i <= 8; i++) begin
                addr = 12'(4*i);
                wr(addr, 32'hffff_ffff);
                rd(addr, value);
                wr(addr, 0);
                rd(addr, value);
                rd(12'h024, value);
            end

            wr(12'h000, 5);
            rd(12'h000, value);
            rd(12'h004, value);
            rd(12'h024, value);
            wr(12'h000, 0);
            rd(12'h000, value);
            wr(12'h000, 1);
            rd(12'h024, value);

            if (env.apb.vif.busy !== 1'b1)
                env.sb.fail("Busy interference did not all occur while busy");

            wait_end();
            read_results();
            for (int i = 2; i <= 8; i++)
                rd(12'(4*i), value);
        endtask
    endclass

    class nna_soft_reset_test extends nna_base_test;
        `uvm_component_utils(nna_soft_reset_test)
        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        task test_body();
            layer_cfg c;
            logic [31:0] value;

            c = new_cfg(5, 5, 4, 3, 1, 4, 0, 0, 3);
            run_layer(c);
            wr(12'h000, 4);
            wr(12'h000, 2);
            read_results();
            rd(12'h000, value);

            for (int trial = 0; trial < 64; trial++) begin
                wr(12'h000, 1);
                repeat ($urandom_range(25, 0))
                    @(negedge env.apb.vif.clk);

                // Some writes also assert start: reset must win.
                wr(12'h000, trial % 3 == 0 ? 32'h3 : 32'h2);
                wait_end();
                read_results();
                for (int i = 2; i <= 8; i++)
                    rd(12'(4*i), value);

                // Reuse the exact tensors and configuration. Partial output
                // from the aborted run is included in the next snapshot.
                wr(12'h000, 1);
                wait_end();
                read_results();

                if (trial >= 11 &&
                    env.sb.reset_busy_wait_count != 0 &&
                    env.sb.reset_busy_nowait_count != 0)
                    break;
            end

            if (env.sb.reset_busy_wait_count == 0)
                env.sb.fail("No soft reset was accepted with a waiting request");
            if (env.sb.reset_busy_nowait_count == 0)
                env.sb.fail("No soft reset was accepted without a waiting request");

            wr(12'h000, 4);
            wr(12'h000, 3);
            wait_end();
            read_results();
            for (int i = 2; i <= 8; i++)
                rd(12'(4*i), value);
        endtask
    endclass

    class nna_irq_test extends nna_base_test;
        `uvm_component_utils(nna_irq_test)
        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        task test_body();
            layer_cfg c;
            logic [31:0] value;

            c = new_cfg(3, 3, 2, 2);
            run_layer(c, 1, 0);
            wr(12'h000, 4);
            read_results();
            wr(12'h000, 0);
            read_results();
            wr(12'h000, 4);
            wr(12'h004, 2);
            read_results();

            run_layer(c, 1, 1);
            wr(12'h004, 4);
            read_results();
            wr(12'h004, 2);
            read_results();

            c = new_cfg(5, 5, 2, 2);
            c.place_and_fill(env.ram);
            make_illegal(c, 8);
            program_cfg(c);
            wr(12'h000, 5);
            wait_end();
            read_results();
            wr(12'h004, 2);
            read_results();
            wr(12'h004, 4);
            read_results();

            wr(12'h000, 3);
            wait_end();
            rd(12'h000, value);
            read_results();
        endtask
    endclass

    class nna_back_to_back_test extends nna_base_test;
        `uvm_component_utils(nna_back_to_back_test)
        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        task test_body();
            layer_cfg c;
            c = new_cfg(2, 3, 1, 2, 0, 2);
            c.place_and_fill(env.ram);
            program_cfg(c);

            // No intervening register reads or tensor reloads.
            for (int i = 0; i < 4; i++) begin
                wr(12'h000, 1);
                wait_end();
            end
            read_results();
            if (env.sb.back_to_back_count < 3)
                env.sb.fail("Did not observe three starts within four cycles of done");
        endtask
    endclass

    class nna_max_test extends nna_base_test;
        `uvm_component_utils(nna_max_test)
        function new(string name, uvm_component parent);
            super.new(name, parent);
        endfunction

        task test_body();
            layer_cfg c;

            c = new_cfg(32, 2, 1, 1, 0, 2, 0, 0, 0);
            run_layer(c);
            c = new_cfg(2, 32, 1, 1, 0, 2, 0, 0, 1);
            run_layer(c);
            c = new_cfg(32, 32, 1, 1, 0, 2, 0, 0, 2);
            run_layer(c);
            c = new_cfg(1, 1, 512, 1, 0, 6, 0, 0, 3);
            run_layer(c);
            c = new_cfg(1, 1, 1, 32, 0, 0);
            run_layer(c, 1, 0, 2);

            // Fill intermediate coverage bins without combining maxima.
            c = new_cfg(16, 17, 1, 16, 0, 16, 0, 0, 1);
            run_layer(c);
            c = new_cfg(3, 3, 16, 3, 0, 31, 0, 0, 2);
            run_layer(c);
            c = new_cfg(1, 1, 256, 1, 0, 1, 0, 0, 3);
            run_layer(c);
        endtask
    endclass
endpackage
