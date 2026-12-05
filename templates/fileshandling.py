# file=open("messho.txt","w")
# file.write("Product are very chip")
# file.close()

# file=open("messho.txt","r")
# print(file.read())
# file.close()

# file=open("messho.txt","w")
# file.write("explore the products")
# file.close()

# file=open("messho.txt","a")
# file.write("Kurti,choco")
# file.close()

# file=open("messho.txt","r")
# print(file.read())
# file.close()

# file=open("messho.txt","r")
# print(file.readline())
# file.close()

# file=open("messho.txt","r")
# print(file.readlines())
# file.close()
# file=open("jjk.txt","w")
# file.write("hi")
# # file.close()

# with open("messho.txt","r") as file:
#     print(file.read())

# import csv
# with open("flipkart.csv","w") as file:
#     writer=csv.writer(file)
#     writer.writerow(["Rat",99])
# import csv
# with open("flipkart.csv","a") as file:
#     writer=csv.writer(file)
#     writer.writerow(["chicken",180])
# import csv
# with open("flipkart.csv","r") as file:
#     reader=csv.reader(file)
#     for row in reader:
#         print(row)
import json
student={
    "name":"tazif",
    "age":19
}
with open("student.json","w") as file:
    json.dump(student,file)






