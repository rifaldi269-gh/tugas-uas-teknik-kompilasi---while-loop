"""
Simulasi Tahapan Kompilasi - Konstruksi: WHILE LOOP
Tugas UAS - Teknik Kompilasi

Pattern/BNF yang digunakan:
<while_stmt> ::= "while" "(" <condition> ")" "{" <statements> "}"
<condition>  ::= <identifier> <relop> <number>
<relop>      ::= "<" | ">" | "<=" | ">=" | "==" | "!="
<statements> ::= <statement> | <statement> <statements>
<statement>  ::= <identifier> "=" <expression> ";"
<expression> ::= <identifier> <op> <identifier>
                | <identifier> <op> <number>
                | <identifier>
<op>         ::= "+" | "-" | "*" | "/"

Contoh input yang didukung:
    while (i < 10) {
        total = total + i;
        i = i + 1;
    }
"""

import re


class WhileCompiler:
    def __init__(self, source_code):
        self.source_code = source_code
        self.tokens = []
        self.ast = None
        self.temp_count = 0
        self.label_count = 0
        self.tac = []
        self.declared_vars = set()

    
    def lexical_analysis(self):
        token_spec = [
            ("WHILE",   r"\bwhile\b"),
            ("NUMBER",  r"\d+(\.\d+)?"),
            ("RELOP",   r"<=|>=|==|!=|<|>"),
            ("ASSIGN",  r"="),
            ("OP",      r"[+\-*/]"),
            ("LPAREN",  r"\("),
            ("RPAREN",  r"\)"),
            ("LBRACE",  r"\{"),
            ("RBRACE",  r"\}"),
            ("SEMI",    r";"),
            ("ID",      r"[a-zA-Z_][a-zA-Z0-9_]*"),
            ("SKIP",    r"[ \t\n]+"),
            ("MISMATCH", r"."),
        ]
        tok_regex = "|".join(f"(?P<{name}>{pattern})" for name, pattern in token_spec)
        for m in re.finditer(tok_regex, self.source_code):
            kind = m.lastgroup
            value = m.group()
            if kind == "SKIP":
                continue
            if kind == "MISMATCH":
                raise SyntaxError(f"Token tidak dikenal: {value!r}")
            self.tokens.append((kind, value))

        print("=== TAHAP 1: ANALISIS LEKSIKAL ===")
        for kind, value in self.tokens:
            print(f"  <{kind}, '{value}'>")
        print()
        return self.tokens

    
    def syntax_analysis(self):
        self.pos = 0

        def peek():
            return self.tokens[self.pos] if self.pos < len(self.tokens) else (None, None)

        def eat(expected_kind):
            kind, value = peek()
            if kind != expected_kind:
                raise SyntaxError(f"Diharapkan {expected_kind}, ditemukan {kind} ('{value}')")
            self.pos += 1
            return value

        def parse_condition():
            left = eat("ID")
            op = eat("RELOP")
            right = eat("NUMBER")
            return {"type": "condition", "left": left, "op": op, "right": right}

        def parse_expression():
            first = self.tokens[self.pos]
            eat(first[0])
            kind, value = peek()
            if kind == "OP":
                op = eat("OP")
                kind2, val2 = peek()
                right = eat(kind2)
                return {"type": "binop", "left": first[1], "op": op, "right": right}
            return {"type": "value", "value": first[1]}

        def parse_statement():
            var = eat("ID")
            eat("ASSIGN")
            expr = parse_expression()
            eat("SEMI")
            self.declared_vars.add(var)
            return {"type": "assign", "target": var, "expr": expr}

        def parse_statements():
            stmts = []
            while peek()[0] != "RBRACE":
                stmts.append(parse_statement())
            return stmts

        def parse_while():
            eat("WHILE")
            eat("LPAREN")
            cond = parse_condition()
            eat("RPAREN")
            eat("LBRACE")
            body = parse_statements()
            eat("RBRACE")
            return {"type": "while", "condition": cond, "body": body}

        self.ast = parse_while()

        print("=== TAHAP 2: ANALISIS SINTAKSIS (AST) ===")
        self._print_ast(self.ast)
        print()
        return self.ast

    def _print_ast(self, node, indent=0):
        pad = "  " * indent
        if node["type"] == "while":
            print(f"{pad}WhileStmt")
            print(f"{pad}  Condition: {node['condition']['left']} {node['condition']['op']} {node['condition']['right']}")
            print(f"{pad}  Body:")
            for stmt in node["body"]:
                self._print_ast(stmt, indent + 2)
        elif node["type"] == "assign":
            expr = node["expr"]
            if expr["type"] == "binop":
                expr_str = f"{expr['left']} {expr['op']} {expr['right']}"
            else:
                expr_str = expr["value"]
            print(f"{pad}Assign: {node['target']} = {expr_str}")

   
    def semantic_analysis(self):
        print("=== TAHAP 3: ANALISIS SEMANTIK ===")
        errors = []
        known_vars = set()

        cond = self.ast["condition"]
        known_vars.add(cond["left"])  # variabel kondisi dianggap sudah ada (loop counter)

        for stmt in self.ast["body"]:
            target = stmt["target"]
            expr = stmt["expr"]
            if expr["type"] == "binop":
                for operand in (expr["left"], expr["right"]):
                    if operand.isidentifier() and not operand[0].isdigit():
                        if operand not in known_vars and operand != target:
                            errors.append(f"Variabel '{operand}' digunakan sebelum diberi nilai")
            known_vars.add(target)

        if cond["left"] not in known_vars:
            errors.append(f"Variabel kondisi '{cond['left']}' tidak pernah dideklarasikan")

        if errors:
            for e in errors:
                print(f"  [ERROR] {e}")
        else:
            print("  Tidak ditemukan kesalahan semantik.")
            print(f"  Variabel terdeteksi: {sorted(known_vars)}")
        print()
        return errors

   
    def new_temp(self):
        self.temp_count += 1
        return f"t{self.temp_count}"

    def new_label(self):
        self.label_count += 1
        return f"L{self.label_count}"

    def generate_tac(self):
        print("=== TAHAP 4: GENERASI KODE ANTARA (TAC) ===")

        l_start = self.new_label()
        l_body = self.new_label()
        l_end = self.new_label()

        cond = self.ast["condition"]
        self.tac.append(f"{l_start}: if {cond['left']} {cond['op']} {cond['right']} goto {l_body}")
        self.tac.append(f"    goto {l_end}")
        self.tac.append(f"{l_body}:")

        for stmt in self.ast["body"]:
            expr = stmt["expr"]
            if expr["type"] == "binop":
                temp = self.new_temp()
                self.tac.append(f"    {temp} = {expr['left']} {expr['op']} {expr['right']}")
                self.tac.append(f"    {stmt['target']} = {temp}")
            else:
                self.tac.append(f"    {stmt['target']} = {expr['value']}")

        self.tac.append(f"    goto {l_start}")
        self.tac.append(f"{l_end}:")

        for line in self.tac:
            print(f"  {line}")
        print()
        return self.tac

    
    def compile(self):
        self.lexical_analysis()
        self.syntax_analysis()
        errors = self.semantic_analysis()
        if errors:
            print("Kompilasi dihentikan karena kesalahan semantik.")
            return
        self.generate_tac()


if __name__ == "__main__":
    source = """
    while (i < 10) {
        total = total + i;
        i = i + 1;
    }
    """
    compiler = WhileCompiler(source)
    compiler.compile()
