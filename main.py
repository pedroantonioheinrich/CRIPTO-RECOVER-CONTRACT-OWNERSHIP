import time
from web3 import Web3
from eth_account import Account

# --- CONFIGURAÇÕES DE CONEXÃO ---
# DICA: Use um RPC premium se possível. O público pode ser lento.
RPC_URL = "https://bsc-dataseed.binance.org/" 
web3 = Web3(Web3.HTTPProvider(RPC_URL))

# --- CONFIGURAÇÕES DAS CARTEIRAS ---

# 1. Carteira que vai PAGAR o gás (Segura)
SENDER_PRIV_KEY = "CHAVE_PRIVADA_DA_CARTEIRA_COM_BNB"
SENDER_ADDR = Account.from_key(SENDER_PRIV_KEY).address

# 2. Carteira Comprometida (A que possui o contrato)
HACKED_PRIV_KEY = "SUA_CHAVE_PRIVADA_DA_CARTEIRA_ROUBADA"
HACKED_ADDR = Account.from_key(HACKED_PRIV_KEY).address

# 3. Carteira Nova (Para onde o contrato vai)
NEW_OWNER_ADDR = "ENDERECO_DA_SUA_NOVA_CARTEIRA_LIMPA"

# --- DADOS DO CONTRATO ---
TOKEN_ADDR = "0x7eec8576b4c306c713c58d3cd88d7f0afbab6b37"
ABI = [
    {
        "inputs": [{"internalType": "address", "name": "newOwner", "type": "address"}],
        "name": "transferOwnership",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function"
    }
]

contract = web3.eth.contract(address=TOKEN_ADDR, abi=ABI)

def rescue_contract():
    print(f"Iniciando operação de resgate...")
    
    # 1. Preparar Transação de Transferência de Posse (A que o bot quer impedir)
    # Usamos um Gas Price muito alto (ex: 50 gwei ou mais) para passar na frente
    gas_price = web3.to_wei('50', 'gwei') 
    
    current_nonce_hacked = web3.eth.get_transaction_count(HACKED_ADDR)
    
    tx_transfer = contract.functions.transferOwnership(NEW_OWNER_ADDR).build_transaction({
        'chainId': 56,
        'gas': 150000,
        'gasPrice': gas_price,
        'nonce': current_nonce_hacked,
    })
    
    signed_transfer = web3.eth.account.sign_transaction(tx_transfer, HACKED_PRIV_KEY)

    # 2. Preparar Transação de Envio de BNB (Para pagar o gás da acima)
    # Calculamos o valor exato do gás necessário: gas * gas_price
    amount_to_send = 150000 * gas_price 
    
    tx_funding = {
        'to': HACKED_ADDR,
        'value': amount_to_send,
        'gas': 21000,
        'gasPrice': gas_price,
        'nonce': web3.eth.get_transaction_count(SENDER_ADDR),
        'chainId': 56
    }
    
    signed_funding = web3.eth.account.sign_transaction(tx_funding, SENDER_PRIV_KEY)

    print(f"Enviando BNB de {SENDER_ADDR} para {HACKED_ADDR}...")
    
    # ENVIAR AMBAS QUASE SIMULTANEAMENTE
    try:
        # Envia o BNB
        tx_fund_hash = web3.eth.send_raw_transaction(signed_funding.rawTransaction)
        print(f"1. BNB enviado! Hash: {web3.to_hex(tx_fund_hash)}")
        
        # O pulo do gato: Disparamos a transferência imediatamente em loop
        print("2. Tentando forçar a transferência de posse...")
        for i in range(10): # Tenta enviar 10 vezes seguidas para garantir entrada no bloco
            try:
                res_hash = web3.eth.send_raw_transaction(signed_transfer.rawTransaction)
                print(f"Sucesso na tentativa {i+1}! Hash: {web3.to_hex(res_hash)}")
                return
            except Exception as e:
                print(f"Tentativa {i+1} falhou (provavelmente o BNB ainda não caiu): {e}")
                time.sleep(0.2)
                
    except Exception as e:
        print(f"Erro crítico: {e}")

if __name__ == "__main__":
    rescue_contract()