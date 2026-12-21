// RV32 teaching core. Legal instructions and aligned addresses are a caller contract.
// Separate combinational read ports. Data writes occur at the rising edge in MEM.
module cpu (
    input logic clk, reset,
    output logic [31:0] pc,
    input logic [31:0] insn,
    output logic mem_read, mem_write,
    output logic [31:0] addr, store_data,
    input logic [31:0] load_data,
    output logic retire, reg_write, stall, redirect,
    output logic [31:0] retire_pc, retire_insn, write_data,
    output logic [4:0] write_rd
);
    typedef enum logic [3:0] {ADD,SUB,AND_,XOR_,SLT,ADDI,LW,SW,BEQ,BNE,JAL,JALR,INVALID} op_t;
    typedef struct packed {
        logic valid;
        logic [31:0] pc, word;
    } fetch_t;
    typedef struct packed {
        fetch_t f;
        op_t op;
        logic [4:0] rs1, rs2, rd;
        logic [31:0] a, b, imm;
    } exec_t;
    typedef struct packed {
        fetch_t f;
        op_t op;
        logic [4:0] rd;
        logic [31:0] result, store;
    } result_t;
    logic [31:0] regs [32];
    fetch_t d;
    exec_t dec, x;
    result_t ex, m, wb, w;
    logic [31:0] a, b, target;
    logic use_a, use_b;

    // A zero destination also encodes "no register result" for stores and branches.
    assign retire = w.f.valid && !reset;
    assign retire_pc = w.f.pc;
    assign retire_insn = w.f.word;
    assign reg_write = retire && w.rd != 0;
    assign write_rd = w.rd;
    assign write_data = w.result;

    function automatic logic [31:0] read_reg(input logic [4:0] r);
        if (r == 0) return 0;
        // Write-through for WB and ID in the same cycle.
        if (reg_write && write_rd == r) return write_data;
        return regs[r];
    endfunction

    always_comb begin : decode
        logic [31:0] i;
        i = d.word;
        dec = '0;
        dec.f = d;
        dec.op = INVALID;
        dec.rs1 = i[19:15];
        dec.rs2 = i[24:20];
        dec.rd = i[11:7];
        dec.imm = {{20{i[31]}}, i[31:20]};
        use_a = 1;
        use_b = 0;
        case (i[6:0])
            7'h13: if (i[14:12] == 0) dec.op = ADDI;
            7'h33: begin
                use_b = 1;
                // TODO LAB 1: Decode the five R-type operations using funct7 and funct3.
            end
            // TODO LAB 3: Decode LW and SW. Mark store data as a source and clear its rd.
            // TODO LAB 4: Decode BEQ, BNE, JAL and JALR. Reconstruct byte offsets.
            default: dec.op = INVALID;
        endcase
        if (dec.op == INVALID) dec.rd = 0;
        dec.a = read_reg(dec.rs1);
        dec.b = read_reg(dec.rs2);
    end

    function automatic logic [31:0] bypass(input logic [4:0] r, input logic [31:0] saved);
        // TODO LAB 2: Prefer the newest valid match. A load address is not a loaded value.
        return saved;
    endfunction

    always_comb begin : execute
        a = bypass(x.rs1,x.a);
        b = bypass(x.rs2,x.b);
        ex = '0;
        ex.f = x.f;
        ex.op = x.op;
        ex.rd = x.rd;
        ex.store = b;
        target = x.f.pc + x.imm;
        redirect = 0;
        case (x.op)
            ADDI: ex.result = a + x.imm;
            // TODO LAB 1: Implement the five register-register ALU results.
            // TODO LAB 3: Compute the effective byte address.
            // TODO LAB 4: Resolve control in EX, forwarding both operands as needed.
            default: ex.result = 0;
        endcase
    end

    always_comb begin : memory
        addr = m.result;
        store_data = m.store;
        mem_read = !reset && m.f.valid && m.op == LW;
        mem_write = !reset && m.f.valid && m.op == SW;
        wb = m;
        stall = 0;
        // TODO LAB 3: Return load data and interlock only a genuine load-use dependence.
    end

    always_ff @(posedge clk) begin
        if (reset) begin
            pc <= 0;
            d <= '0;
            x <= '0;
            m <= '0;
            w <= '0;
            for (int r=0; r<32; r++) regs[r] <= 0;
        end else begin
            if (reg_write) regs[write_rd] <= write_data;
            w <= wb;
            m <= ex;
            if (redirect) begin
                // TODO LAB 4: Replace this fall-through with a redirect and two kills.
            end else if (stall) begin
                // TODO LAB 3: Hold fetch and decode. What belongs in the next EX slot?
            end else begin
                pc <= pc + 4;
                d <= '{valid:1'b1, pc:pc, word:insn};
                x <= dec;
            end
        end
    end
endmodule
