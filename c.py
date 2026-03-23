from flask import Flask, request
import numpy as np
import matplotlib.pyplot as plt
import base64
from io import BytesIO

# 🔥 AJOUT
import time
import psutil
import os

app = Flask(__name__)

@app.route("/", methods=["GET","POST"])
def index():

    diagram=""
    table=""

    if request.method=="POST":

        # 🔥 DEBUT MESURE
        start_time = time.time()
        process = psutil.Process(os.getpid())
        mem_before = process.memory_info().rss / 1024**2

        y0=float(request.form["y0"])
        m=float(request.form["m"])
        G=float(request.form["G"])
        L=float(request.form["L"])
        tau_min=float(request.form["tau_min"])

        # conversion fraction -> rapport molaire
        Y0 = y0/(1-y0)

        # facteur d'absorption
        A = L/(m*G)
        factor = 1/(1+A)

        Y_vals=[Y0]
        X_vals=[0]

        tau=0
        n=0

        # -------------------
        # calcul automatique des étages
        # -------------------
        while True:

            Yi_next = Y_vals[-1]*factor
            Xi_next = Yi_next/m

            Y_vals.append(Yi_next)
            X_vals.append(Xi_next)

            n += 1

            tau = (Y0-Yi_next)/Y0*100

            if tau_min <= tau :
                break

        benzene = G*(Y0-Y_vals[-1])

        # -------------------
        # diagramme
        # -------------------
        plt.figure(figsize=(7,5))

        X_eq=np.linspace(0,max(X_vals)*1.1,100)
        plt.plot(X_eq,m*X_eq,'g-',label=f'Equilibre Y={m}X')

        for i in range(1,n+1):

            x_op=[0,X_vals[i]]
            y_op=[Y_vals[i-1],Y_vals[i]]

            plt.plot(x_op,y_op,'r--',label="Droite opératoire" if i==1 else "")
            plt.scatter(X_vals[i],Y_vals[i])

        plt.xlabel("Rapport molaire liquide X")
        plt.ylabel("Rapport molaire gaz Y")
        plt.title("Diagramme McCabe-Thiele")
        plt.grid(True,linestyle=':')
        plt.legend()

        buf=BytesIO()
        plt.savefig(buf,format="png")
        buf.seek(0)

        img=base64.b64encode(buf.getvalue()).decode()
        diagram=f'<img src="data:image/png;base64,{img}" width="650">'

        # -------------------
        # tableau
        # -------------------
        table="<table><tr><th>Etage</th><th>Xi</th><th>Yi</th><th>τ (%)</th></tr>"

        for i in range(1,n+1):

            tau_i=(Y0-Y_vals[i])/Y0*100

            table+=f"<tr><td>{i}</td><td>{X_vals[i]:.5f}</td><td>{Y_vals[i]:.5f}</td><td>{tau_i:.2f}</td></tr>"

        table+="</table>"

        # 🔥 FIN MESURE
        end_time = time.time()
        mem_after = process.memory_info().rss / 1024**2

        execution_time = end_time - start_time
        memory_used = mem_after - mem_before

        table+=f"""
        <p><b>Facteur d'absorption A :</b> {A:.3f}</p>
        <p><b>Nombre d'étages nécessaires :</b> {n}</p>
        <p><b>Taux final τ :</b> {tau:.2f}%</p>
        <p><b>Benzène absorbé :</b> {benzene:.2f} mol/h</p>

        <hr>

        <p><b>Temps d'exécution :</b> {execution_time:.6f} secondes</p>
        <p><b>Mémoire utilisée :</b> {memory_used:.6f} MB</p>
        """

    return f"""

<html>

<head>

<title>McCabe-Thiele Absorption</title>

<style>

body{{
font-family:Arial;
background:#f4f6f7;
text-align:center;
}}

form{{
background:white;
padding:20px;
width:340px;
margin:auto;
border-radius:10px;
}}

input{{
width:90%;
padding:8px;
margin:5px;
}}

button{{
padding:10px;
background:#2E86C1;
color:white;
border:none;
cursor:pointer;
}}

table{{
margin:auto;
border-collapse:collapse;
margin-top:20px;
}}

td,th{{
border:1px solid black;
padding:8px;
}}

</style>

</head>

<body>

<h1>Diagramme McCabe-Thiele</h1>

<form method="POST">

<label>Fraction molaire y0</label><br>
<input type="number" step="any" name="y0" required><br>

<label>Constante équilibre m</label><br>
<input type="number" step="any" name="m" required><br>

<label>Débit gaz G'</label><br>
<input type="number" step="any" name="G" required><br>

<label>Débit solvant L'</label><br>
<input type="number" step="any" name="L" required><br>

<label>τ minimum (%)</label><br>
<input type="number" step="any" name="tau_min" required><br>

<button type="submit">Calculer</button>

</form>

<br>

{diagram}

{table}

</body>

</html>
"""

if __name__=="__main__":
    app.run(debug=True)