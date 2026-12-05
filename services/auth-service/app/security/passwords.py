import bcrypt
#On garde une empreinte bcrypt, qu'on ne peut pas inverser. À la connexion, on recalcule et on compare 

def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


UNKNOWN_USER_HASH = hash_password("utilisateur-inconnu")
