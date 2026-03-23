from flask import Flask, request
import numpy as np
import matplotlib.pyplot as plt
import base64
from io import BytesIO

app = Flask(__name__)

@app.route("/", methods=["GET","POST"])
def index():

    diagram=""
    table=""

    if request.method=="POST":

        mode=request.form["mode"]

        y0=float(request.form["y0"])
        x0=float(request.form["x0"])
        m=float(request.form["m"])
        G=float(request.form["G"])
        L=float(request.form["L"])
        tau_min=float(request.form["tau_min"])
        tau_max=float(request.form["tau_max"])

        # conversion rapports molaires
        Y0=y0/(1-y0) if y0<1 else 0
        X0=x0/(1-x0) if x0<1 else 0

        Y_vals=[Y0]
        X_vals=[X0]

        if mode=="absorption":
            A=L/(m*G)
            factor=1/(1+A)
        else:
            S=m*G/L
            factor=1/(1+S)

        tau=0
        n=0
        max_iter=100

        while n<max_iter:

            Yi_next=Y_vals[-1]*factor
            Xi_next=Yi_next/m if m!=0 else 0

            Y_vals.append(Yi_next)
            X_vals.append(Xi_next)

            n+=1

            if mode=="absorption":
                tau=(Y0-Yi_next)/Y0*100 if Y0!=0 else 0
            else:
                tau=(X0-Xi_next)/X0*100 if X0!=0 else 0

            if tau_min<=tau<=tau_max:
                break

        solute=G*(Y0-Y_vals[-1])

        # ---------------- diagramme ----------------
        plt.figure(figsize=(7,5))

        Xeq=np.linspace(0,max(X_vals)*1.2,100)
        plt.plot(Xeq,m*Xeq,'g',label="Courbe d'équilibre")

        for i in range(1,n+1):

            x_op=[X_vals[i-1],X_vals[i]]
            y_op=[Y_vals[i-1],Y_vals[i]]

            if mode=="absorption":
                plt.plot(x_op,y_op,'r--',label="Droite opératoire" if i==1 else "")
            else:
                plt.plot(x_op,y_op,'b--',label="Droite stripping" if i==1 else "")

            plt.scatter(X_vals[i],Y_vals[i])

        plt.xlabel("Rapport molaire liquide X")
        plt.ylabel("Rapport molaire gaz Y")
        plt.title("Diagramme McCabe-Thiele")
        plt.grid(True)
        plt.legend()

        buf=BytesIO()
        plt.savefig(buf,format="png")
        buf.seek(0)

        img=base64.b64encode(buf.getvalue()).decode()

        diagram=f'<img src="data:image/png;base64,{img}" width="650">'

        # ---------------- tableau ----------------
        table="<table><tr><th>Etage</th><th>X</th><th>Y</th><th>τ (%)</th></tr>"

        for i in range(1,n+1):

            if mode=="absorption":
                tau_i=(Y0-Y_vals[i])/Y0*100 if Y0!=0 else 0
            else:
                tau_i=(X0-X_vals[i])/X0*100 if X0!=0 else 0

            table+=f"<tr><td>{i}</td><td>{X_vals[i]:.5f}</td><td>{Y_vals[i]:.5f}</td><td>{tau_i:.2f}</td></tr>"

        table+="</table>"

        table+=f"""
        <p><b>Nombre d'étages :</b> {n}</p>
        <p><b>Taux final τ :</b> {tau:.2f}%</p>
        <p><b>Quantité transférée :</b> {solute:.2f}</p>
        """

    return f"""

<html>

<head>

<title>Dashboard Génie Chimique</title>

<style>

body{{
font-family:Arial;
background:linear-gradient(120deg,#0f2027,#203a43,#2c5364);
color:white;
text-align:center;
}}

.container{{
width:900px;
margin:auto;
}}

.card{{
background:white;
color:black;
padding:20px;
border-radius:10px;
margin-top:20px;
}}

input,select{{
width:80%;
padding:8px;
margin:6px;
}}

button{{
padding:10px 20px;
background:#27ae60;
border:none;
color:white;
cursor:pointer;
}}

table{{
margin:auto;
border-collapse:collapse;
margin-top:20px;
background:white;
color:black;
}}

td,th{{
border:1px solid black;
padding:8px;
}}

</style>

</head>

<body>

<div class="container">

<h1>🌡️ Dashboard Génie Chimique</h1>

<div class="card">

<h2>Paramètres</h2>

<form method="POST">

<select name="mode">

<option value="absorption">Absorption</option>
<option value="desorption">Désorption</option>

</select><br>

<input type="number" step="any" name="y0" placeholder="Fraction molaire gaz y0"><br>

<input type="number" step="any" name="x0" placeholder="Fraction molaire liquide x0"><br>

<input type="number" step="any" name="m" placeholder="Constante équilibre m"><br>

<input type="number" step="any" name="G" placeholder="Débit gaz G'"><br>

<input type="number" step="any" name="L" placeholder="Débit liquide L'"><br>

<input type="number" step="any" name="tau_min" placeholder="τ minimum (%)"><br>

<input type="number" step="any" name="tau_max" placeholder="τ maximum (%)"><br>

<button type="submit">Calculer</button>

</form>

</div>

<div class="card">

{diagram}

{table}

</div>

</div>

</body>

</html>
"""

if __name__=="__main__":
    app.run(debug=True)