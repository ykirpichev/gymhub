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
                // LAB 1: Decode the five R-type operations using funct7 and funct3.
                case ({i[31:25],i[14:12]})
                    10'h000: dec.op = ADD;
                    10'h100: dec.op = SUB;
                    10'h007: dec.op = AND_;
                    10'h004: dec.op = XOR_;
                    10'h002: dec.op = SLT;
                    default: dec.op = INVALID;
                endcase
                // END LAB
            end
            // LAB 3: Decode LW and SW. Mark store data as a source and clear its rd.
            7'h03: if (i[14:12] == 2) dec.op = LW;
            7'h23: begin
                if (i[14:12] == 2) dec.op = SW;
                use_b = 1;
                dec.rd = 0;
                dec.imm = {{20{i[31]}}, i[31:25], i[11:7]};
            end
            // END LAB
            // LAB 4: Decode BEQ, BNE, JAL and JALR. Reconstruct byte offsets.
            7'h63: begin
                if (i[14:12] == 0) dec.op = BEQ;
                if (i[14:12] == 1) dec.op = BNE;
                use_b = 1;
                dec.rd = 0;
                dec.imm = {{19{i[31]}},i[31],i[7],i[30:25],i[11:8],1'b0};
            end
            7'h6f: begin
                dec.op = JAL;
                use_a = 0;
                dec.imm = {{11{i[31]}},i[31],i[19:12],i[20],i[30:21],1'b0};
            end
            7'h67: if (i[14:12] == 0) dec.op = JALR;
            // END LAB
            default: dec.op = INVALID;
        endcase
        if (dec.op == INVALID) dec.rd = 0;
        dec.a = read_reg(dec.rs1);
        dec.b = read_reg(dec.rs2);
    end

    function automatic logic [31:0] bypass(input logic [4:0] r, input logic [31:0] saved);
        // LAB 2: Prefer the newest valid match. A load address is not a loaded value.
        if (r == 0) return 0;
        if (m.f.valid && m.rd == r && m.op != LW) return m.result;
        if (reg_write && write_rd == r) return write_data;
        // END LAB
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
            // LAB 1: Implement the five register-register ALU results.
            ADD: ex.result = a+b;
            SUB: ex.result = a-b;
            AND_: ex.result = a & b;
            XOR_: ex.result = a ^ b;
            SLT: ex.result = {31'b0, $signed(a) < $signed(b)};
            // END LAB
            // LAB 3: Compute the effective byte address.
            LW,SW: ex.result = a + x.imm;
            // END LAB
            // LAB 4: Resolve control in EX, forwarding both operands as needed.
            BEQ: redirect = x.f.valid && a == b;
            BNE: redirect = x.f.valid && a != b;
            JAL,JALR: begin
                redirect = x.f.valid;
                ex.result = x.f.pc + 4;
                if (x.op == JALR) target = (a + x.imm) & 32'hffff_fffe;
            end
            // END LAB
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
        // LAB 3: Return load data and interlock only a genuine load-use dependence.
        if (mem_read) wb.result = load_data;
        stall = x.f.valid && x.op == LW && x.rd != 0 && d.valid &&
                ((use_a && x.rd == dec.rs1) || (use_b && x.rd == dec.rs2));
        // END LAB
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
                // LAB 4: Replace this fall-through with a redirect and two kills.
                pc <= target;
                d <= '0;
                x <= '0;
                // END LAB
            end else if (stall) begin
                // LAB 3: Hold fetch and decode. What belongs in the next EX slot?
                x <= '0;
                // END LAB
            end else begin
                pc <= pc + 4;
                d <= '{valid:1'b1, pc:pc, word:insn};
                x <= dec;
            end
        end
    end
endmodule
