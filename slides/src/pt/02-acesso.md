<!-- .slide: class="center" -->

## Capítulo 2

# Acesso ao cluster

*SSH é a porta de entrada — e o primeiro lugar onde boas práticas importam.*

---

## Conexão básica

```bash
# Forma direta
ssh usuario@hostname

# Com chave privada
ssh -i ~/.ssh/id_rsa usuario@hostname

# Porta customizada
ssh -i ~/.ssh/id_rsa -p 5522 usuario@hostname
```

&nbsp;

- A chave evita digitar senha a cada comando
- `chmod 600` na chave e `chmod 700` em `~/.ssh`
- Se a chave vier do PuTTY, converta para OpenSSH:

```bash
puttygen chave.ppk -O private-openssh -o ~/.ssh/id_rsa
```

---

## Configuração permanente

Arquivo `~/.ssh/config`:

```text
Host sagres
    HostName 179.106.49.41
    Port 5522
    User william.vianna
    IdentityFile ~/.ssh/privateKeySagres_openssh
    StrictHostKeyChecking accept-new
```

Depois basta:

```bash
ssh sagres
```

&nbsp;

> Um alias bem configurado reduz erro de digitação e deixa os tutoriais reproduzíveis.

---

## Primeiro contato

```bash
ssh sagres

hostname                 # confirme em qual nó você está
sinfo                    # partições e nós disponíveis
sinfo -p gpu             # apenas a partição GPU
squeue -u "$USER"        # seus jobs
sbatch --version         # SLURM no PATH
```

&nbsp;

> Se `sbatch` não for encontrado, o ambiente não foi carregado: verifique `module` ou o `PATH` do cluster.

---

## Túnel SSH (quando precisar)

Útil para acessar um serviço que só existe na rede interna:

```bash
# Encaminha a porta 11434 do host interno para localhost:11435
ssh -L 11435:172.31.251.1:11434 usuario@hostname
```

- O serviço passa a responder em `localhost:11435` na sua máquina
- O túnel não substitui o SLURM para cargas de cálculo
- Feche o túnel quando terminar

---

## Antes de seguir

- Confirme que você entra no cluster sem senha
- Rode `sinfo` e identifique `cpu` e `gpu`
- Descubra o nome do nó GPU
- Verifique se `sbatch` e `srun` estão no `PATH`
- Nunca execute carga pesada no nó de login

&nbsp;

> No próximo capítulo: o vocabulário que o SLURM usa para descrever tudo isso.
