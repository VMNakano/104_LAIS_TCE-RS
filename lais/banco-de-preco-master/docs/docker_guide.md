# Docker

Docker é um ambiente de virtualização de conteiners que visa isolar e compartilhar ambientes de desenvolvimento sem precisar modificar o ambiente do sistema operacional de base. Isso é realizado através de conteineres que fornecem uma virtualização mais rápida e leve do que a virtualização tradicional de hardware completa.

O Docker cria processos (como os programas normais) que mantém isoladas as dependências das aplicações, garantindo que estejam instaladas apenas as bibliotecas (libs) necessárias para fazer a sua aplicação funcionar.


### Instalação do Docker
Para iniciar o uso de Docker, o primeiro passo é ter instalado o docker de acordo seu sistema operacional.

- Windows: https://docs.docker.com/docker-for-windows/install/

- Mac: https://docs.docker.com/docker-for-mac/install/

- Linux Ubuntu: https://docs.docker.com/install/linux/docker-ce/ubuntu/

Disponível também para outras distros linux como CentOS, Fedora, Debian, etc.

Após a instalação é possível testar se o docker esta instalado corretamente rodando em um terminal o seguinte comando:

`docker run hello-world`


### Imagens

O Docker trabalha com o conceito de imagem, que essencialmente nada mais é do que uma representação imutável de como será efetivamente construído um container. Para colocar um container em funcionamento o Docker precisa sempre ter pelo menos uma imagem de base.

Muitas imagens podem ser baixadas do repositório (a nomenclatura é registry) oficial do Docker (https://hub.docker.com/), ou criadas e compiladas localmentes.

Nesse registry podemos ter imagens oficiais e não oficiais de diversos serviços, aplicações e sistemas operacionais.

#### Alguns comandos básicos para trabalhar com imagens

**Baixando uma imagem:**

`docker pull <nomedaimagem>` 

exemplo: 

`docker pull ubuntu`

Esse comando irá baixar a imagem com a última versão do sistema operacional ubuntu e torna-lo disponível para utilização em containers locais do seu docker.

**Listando as imagens disponíves:**

`docker images`


### Containers


Containers são como VM enxutas. Os itens empacotados, ou até mesmo um ambiente inteiro,são dispostos através de containers e se tornam portáveis facilitando o trabalho em conjunto.

A partir das imagens podemos iniciar quantos containers quisermos através do comando `docker run`.

Para acessarmos um terminal do Ubuntu podemos usar o comando `docker run -i -t ubuntu`. O parâmetro `-i` indica que queremos um container interativo, o `-t` indica que queremos anexar o terminal virtual `tty` do container ao nosso host.

Para **listar** todos os containers em execução podemos utilizamos o comando `docker ps`

Nessa listagem teremos informações sobre os containers em execução, como id, imagem base, comando inicial, há quanto tempo foi criado, status, quais portas estão disponíveis e/ou mapeadas para acesso e o nome do mesmo

Para **remover** um container podemos usar o comando `docker rm` e informar o id ou o nome do container.


# Dockerfile

O Dockerfile é o meio que utilizamos para criar nossas próprias imagens. Ele serve como uma espécie de receita permitindo definir um ambiente personalizado e próprio para os nossos projetos.

(https://docs.docker.com/engine/reference/builder/)

### Algumas instruções básicas presentes no Dockerfile

`FROM` instrução obrigatória, define qual será o ponto de partida da imagem que criaremos com o nosso Dockerfile.

Exemplo: para utilizar a imagem do Java para produzir o container `FROM openjdk`


`RUN` instrução que define quais serão os comandos executados na etapa de criação de camadas da imagem.

Exemplo: 
```
FROM ubuntu:19.04
RUN apt-get update
RUN apt-get install openjdk-8-jdk -y
```

`ADD` faz uma cópia de um arquivo, diretório ou até mesmo download de uma URL da nossa máquina host para dentro da imagem.

```
FROM ubuntu:19.04
RUN apt-get update
RUN ["apt-get", "install", "openjdk-8-jdk" ,"-y"]
ADD arquivo-local arquivo-transferido
```

Caso o arquivo que esteja sendo passado seja um arquivo de extensão tar, ele fará a descompressão automaticamente além do fato já mencionado de poder fazer download de arquivos por URLS.

`COPY` permite apenas a passagem de arquivos ou diretórios, diferente do ADD, que permite downloads.

```
FROM ubuntu:19.04
RUN apt-get update
RUN ["apt-get", "install", "openjdk-8-jdk" ,"-y"]
COPY arquivo-local arquivo-transferido
```


Após escrever um Dockerfile é possível constuir uma imagem a partir dele executando o `docker build .` e depois rodar o container com o `docker run`.


Mais informações e outros comandos disponível no Dockerfile:

https://kapeli.com/cheat_sheets/Dockerfile.docset/Contents/Resources/Documents/index

https://docs.docker.com/develop/develop-images/dockerfile_best-practices/



# Docker Compose

Utilizado para comunicar e especificar as propriedades de cada container. As definições do docker compose são mantidas e compartilhadas através de arquivos `.yml` (YAML https://pt.wikipedia.org/wiki/YAML). 

Exemplo de definição de um `docker-compose.yml` para uma aplicação:

````
version: '3.4'
services:
    app:
        image: tce/web
        container_name: tce_app
        ports:
          - 8080:80
````

Acima definimos qual a versão do docker compose estamos utilizando ('3.4'), a definição do serviço (app) com uma imagem (tce/web) atribuida, nome do container e uma porta padrão para acesso externo.

Quando trabalhamos com o docker compose podemos gerenciar e configurar vários containers e definir a dependência entre eles, vamos supor (ainda no exemplo acima) que a aplicação depende de um banco de dados MySQL (poderia ser qualquer outro serviço, ou vários serviços). Poderiamos continuar a configuração desse docker compose da seguinte maneira:

````
version: '3.4'
services:
    app:
        image: tce/web
        container_name: tce_app
        ports:
          - 8080:80
        depends_on:
          - db
    db:
        image: mysql
        container_name: db
        environment:
            - MYSQL_USER=root
            - MYSQL_ALLOW_EMPTY_PASSWORD=yes
            - MYSQL_DATABASE=tce
````

Note que utilizamos acima a sintaxe para relacionar o serviço db com app através do `depends_on`, além de configurarmos algumas variaveis de ambiente especifica desse serviço no exemplo.

### Alguns comandos básicos para uso do docker compose:

`docker-compose build` 
irá rodar tudo que esta definido no Dockerfile, geralmente rodamos uma primeira vez no build do projeto para baixar e compilar as imagens e depois somente quando existem alterações no Dockerfile. 

`docker-compose up` irá rodar os seus containers no terminal e mantendo um output do que esta sendo executado.

`docker-compose up -d` roda os containers, porém em um processo em background liberando assim o uso do terminal.

`docker-compose stop` irá parar todos containers.

`docker-compose down` além de parar remove todos containers.


Mais informações e links úteis sobre docker compose:

https://docs.docker.com/compose/

https://devhints.io/docker-compose