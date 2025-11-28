import os
import multiprocessing

def worker(comando):
    os.system(comando)

if __name__ == '__main__':
    jobs = []
    lista_comandos = [
						"D:\\bollmann\\workspace\\teste_banco\\bat\\adriano_web.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\alex_web.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\bernardo_web.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\carolina_web.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\daniel_web.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\genesis_web.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\isana_web.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\leandro_web.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\michele_web.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\worker1.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\worker2.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\worker3.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\worker4.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\worker5.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\worker6.bat",
						"D:\\bollmann\\workspace\\teste_banco\\bat\\web_item.bat",
						
					]
    for comando in lista_comandos:
        p = multiprocessing.Process(target=worker, args=(comando,))
        jobs.append(p)
        p.start()


