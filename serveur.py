import os
import random
import string
from flask import Flask, request
from flask_socketio import SocketIO, emit, join_room

# ==================================
# CONFIGURATION DU SERVEUR (RENDER)
# ==================================

app = Flask(__name__)
app.config["SECRET_KEY"] = "morpion_secret"

socketio = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet")

parties = {}


@app.route("/")
def index():
  return "Serveur Tic Tac Toe 3D Deluxe en ligne !"


# ==================================
# VERIFIER LE GAGNANT
# ==================================


def verifier_gagnant(plateau):
  combinaisons = [
      (0, 1, 2),
      (3, 4, 5),
      (6, 7, 8),
      (0, 3, 6),
      (1, 4, 7),
      (2, 5, 8),
      (0, 4, 8),
      (2, 4, 6),
  ]

  for a, b, c in combinaisons:
    if plateau[a] != "" and plateau[a] == plateau[b] == plateau[c]:
      return plateau[a]

  return None


# ==================================
# CREER UNE PARTIE
# ==================================


@socketio.on("creer_partie")
def creer_partie():
  code = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

  while code in parties:
    code = "".join(random.choices(string.ascii_uppercase + string.digits, k=6))

  parties[code] = {
      "joueurs": {request.sid: "X"},
      "plateau": [""] * 9,
      "tour": "X",
      "terminee": False,
  }

  join_room(code)

  emit("partie_creee", {"code": code, "symbole": "X"})

  print("PARTIE CREEE :", code)


# ==================================
# REJOINDRE UNE PARTIE
# ==================================


@socketio.on("rejoindre_partie")
def rejoindre_partie(data):
  code = data.get("code", "").strip().upper()
  print("CODE RECU :", code)

  if code not in parties:
    emit("erreur", {"message": "Code invalide !"})
    return

  partie = parties[code]

  if partie["terminee"]:
    emit("erreur", {"message": "Cette partie est terminée !"})
    return

  if len(partie["joueurs"]) >= 2:
    emit("erreur", {"message": "La partie est complète !"})
    return

  partie["joueurs"][request.sid] = "O"
  join_room(code)

  emit("partie_rejointe", {"code": code, "symbole": "O"})

  emit(
      "joueur_connecte", {"message": "Le deuxième joueur a rejoint !"}, to=code
  )

  print("JOUEUR 2 CONNECTE :", request.sid)


# ==================================
# JOUER UN COUP
# ==================================


@socketio.on("jouer_coup")
def jouer_coup(data):
  code = data.get("code")
  position = data.get("position")

  if code not in parties:
    return

  partie = parties[code]

  if partie["terminee"]:
    return

  if len(partie["joueurs"]) != 2:
    return

  symbole = partie["joueurs"].get(request.sid)

  if symbole is None or symbole != partie["tour"]:
    return

  if not isinstance(position, int) or not 0 <= position < 9:
    return

  if partie["plateau"][position] != "":
    return

  # Enregistrer le coup
  partie["plateau"][position] = symbole

  # Vérifier le gagnant
  gagnant = verifier_gagnant(partie["plateau"])
  nul = False

  if gagnant is not None:
    partie["terminee"] = True
  elif "" not in partie["plateau"]:
    nul = True
    partie["terminee"] = True

  # Changer le tour
  if not partie["terminee"]:
    partie["tour"] = "O" if symbole == "X" else "X"

  # Envoyer les informations aux deux joueurs
  emit(
      "coup_joue",
      {
          "position": position,
          "symbole": symbole,
          "plateau": partie["plateau"],
          "tour": partie["tour"],
          "gagnant": gagnant,
          "nul": nul,
          "terminee": partie["terminee"],
      },
      to=code,
  )

  print("COUP JOUE :", symbole, position)

  if partie["terminee"]:
    print("PARTIE TERMINEE :", code)


# ==================================
# DECONNEXION
# ==================================


@socketio.on("disconnect")
def deconnexion():
  for code in list(parties.keys()):
    partie = parties[code]

    if request.sid in partie["joueurs"]:
      del partie["joueurs"][request.sid]

      emit("erreur", {"message": "Un joueur a quitté la partie."}, to=code)

      del parties[code]
      print("PARTIE SUPPRIMEE :", code)
      break


# ==================================
# LANCEMENT DU SERVEUR
# ==================================

if __name__ == "__main__":
  port = int(os.environ.get("PORT", 5000))
  print("================================")
  print("SERVEUR MORPION DEMARRE")
  print(f"Port : {port}")
  print("================================")

  socketio.run(
      app,
      host="0.0.0.0",
      port=port,
      debug=False,
      allow_unsafe_werkzeug=True,
  )