// Bridge from the PicoRV32 native memory bus to APB4 (SPEC section 4).
//
//   IDLE  --m_valid-->  SETUP (PSEL=1, PENABLE=0)  -->  ACCESS (PSEL=1,
//   PENABLE=1, wait for PREADY)  -->  IDLE
//
// m_ready is 1 in the ACCESS cycle in which PREADY is 1; read data is passed
// straight through in that cycle. The CPU holds address, data and strobes
// stable while m_valid is 1 and drops m_valid in the cycle after m_ready, so
// the APB signals are stable from SETUP to the end of ACCESS as APB requires.
//
// Address decode (offsets inside the 64 KB peripheral region):
//   0x0000-0x0FFF  slave 0 (NNA),  0x1000-0x1FFF  slave 1 (UART).
// An access to any other offset selects no slave, completes like a normal
// transfer, reads 0, and raises `decode_miss` for one cycle.
module soc_apb_bridge (
    input  logic        clk,
    input  logic        resetn,

    input  logic        m_valid,      // already decoded for the APB region
    output logic        m_ready,
    input  logic [31:0] m_addr,
    input  logic [31:0] m_wdata,
    input  logic [3:0]  m_wstrb,
    output logic [31:0] m_rdata,

    output logic [1:0]  psel,
    output logic        penable,
    output logic        pwrite,
    output logic [11:0] paddr,
    output logic [31:0] pwdata,
    output logic [3:0]  pstrb,
    output logic [2:0]  pprot,
    input  logic [31:0] prdata0,
    input  logic        pready0,
    input  logic [31:0] prdata1,
    input  logic        pready1,

    output logic        decode_miss
);

    typedef enum logic [1:0] {
        B_IDLE   = 2'd0,
        B_SETUP  = 2'd1,
        B_ACCESS = 2'd2
    } bstate_t;

    bstate_t state;
    logic    hit0;
    logic    hit1;
    logic    active;
    logic    slave_ready;

    assign hit0   = (m_addr[15:12] == 4'h0);
    assign hit1   = (m_addr[15:12] == 4'h1);
    assign active = (state != B_IDLE);

    assign psel    = {active && hit1, active && hit0};
    assign penable = (state == B_ACCESS);
    assign pwrite  = |m_wstrb;
    assign paddr   = m_addr[11:0];
    assign pwdata  = m_wdata;
    assign pstrb   = m_wstrb;
    assign pprot   = 3'b000;

    assign slave_ready = hit0 ? pready0 : (hit1 ? pready1 : 1'b1);
    assign m_ready     = (state == B_ACCESS) && slave_ready;
    assign m_rdata     = hit0 ? prdata0 : (hit1 ? prdata1 : 32'd0);
    assign decode_miss = m_ready && !hit0 && !hit1;

    always_ff @(posedge clk) begin
        if (!resetn) begin
            state <= B_IDLE;
        end else begin
            unique case (state)
                B_IDLE:   if (m_valid)     state <= B_SETUP;
                B_SETUP:                   state <= B_ACCESS;
                B_ACCESS: if (slave_ready) state <= B_IDLE;
                default:                   state <= B_IDLE;
            endcase
        end
    end

    logic unused;
    assign unused = &{1'b0, m_addr[31:16]};

endmodule
